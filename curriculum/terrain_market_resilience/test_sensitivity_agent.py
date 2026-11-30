import copy
import unittest
from unittest.mock import patch
import sensitivity_agent as agent


class AgentTests(unittest.TestCase):
    def test_planners_and_observations(self):
        for name in agent.FIXTURES:
            for tool in agent.TOOLS:
                packet = agent.investigate(name, lambda context: tool)
                self.assertEqual(packet["follow_up"]["tool"], tool)
                self.assertEqual(packet["review_status"], "pending")
                self.assertTrue(packet["follow_up"]["observations"])
        packet = agent.investigate("terrain")
        self.assertEqual(packet["study"]["review_cells"], [[1, 1], [1, 3]])
        self.assertEqual(packet["planner"], "offline rule")

    def test_reject_unlisted_action(self):
        with self.assertRaises(ValueError):
            agent.investigate("terrain", lambda context: "execute")

    def test_refuse_corrupt_rank_before_planning(self):
        grid, start, end, _ = agent.fixture("terrain")
        report = copy.deepcopy(agent.investigate_omissions(grid, start, end))
        report["ranking"].pop()
        with patch.object(agent, "investigate_omissions", return_value=report):
            with self.assertRaisesRegex(ValueError, "ranking"):
                agent.investigate("terrain", lambda _: self.fail("unverified input"))

    def test_model_selection_contract(self):
        import io
        import json
        response = {"status": "completed", "output": [{"content": [{
            "type": "output_text", "text": '{"tool":"adjacency"}'}]}]}
        with patch.dict("os.environ", OPENAI_API_KEY="test"), patch.object(
                agent, "HTTPSConnection") as connect:
            connection = connect.return_value
            reply = io.BytesIO(json.dumps(response).encode())
            reply.status = 200
            connection.getresponse.return_value = reply
            self.assertEqual(agent.model_choice({"fixture": "terrain"}, "example"), "adjacency")
            connect.assert_called_once_with("api.openai.com", timeout=60)
            self.assertEqual(connection.request.call_args.args, ("POST", "/v1/responses"))
            request = json.loads(connection.request.call_args.kwargs["body"])
            self.assertFalse(request["store"])
            self.assertEqual(request["model"], "example")
            connection.close.assert_called_once()

    def test_planner_rejects_redirect(self):
        with patch.dict("os.environ", OPENAI_API_KEY="test"), patch.object(
                agent, "HTTPSConnection") as connect:
            connection = connect.return_value
            connection.getresponse.return_value.status = 307
            with self.assertRaisesRegex(ValueError, "HTTP 307"):
                agent.model_choice({}, "example")
            connection.request.assert_called_once()
            connection.close.assert_called_once()


    def sdk_fixture(self, response):
        from types import SimpleNamespace
        from unittest.mock import MagicMock
        sdk, http = MagicMock(), MagicMock()
        client = sdk.OpenAI.return_value.__enter__.return_value
        client.responses.create.return_value = response
        return {"openai": SimpleNamespace(OpenAI=sdk.OpenAI),
                "httpx": SimpleNamespace(Client=http.Client)}, sdk, http, client

    def test_sdk_request_is_provider_scoped_and_bounded(self):
        import json
        from types import SimpleNamespace as N
        response = N(status="completed", output=[N(type="message", role="assistant",
                     status="completed", content=[N(type="output_text", text='{"tool":"adjacency"}')])])
        modules, sdk, http, client = self.sdk_fixture(response)
        packet = agent.investigate("terrain")
        packet["untrusted_extra"] = "DO_NOT_SEND"
        with patch.dict("sys.modules", modules), patch.dict(
                "os.environ", OPENAI_API_KEY="openai-test", XAI_API_KEY="xai-test"):
            self.assertEqual(agent.sdk_model_choice(packet, "example"), "adjacency")
        http.Client.assert_called_once_with(follow_redirects=False, trust_env=False, timeout=60.0)
        kwargs = sdk.OpenAI.call_args.kwargs
        self.assertEqual(kwargs["base_url"], "https://api.openai.com/v1")
        self.assertEqual(kwargs["api_key"], "openai-test")
        self.assertEqual(kwargs["max_retries"], 0)
        client.responses.create.assert_called_once()
        request = client.responses.create.call_args.kwargs
        self.assertFalse(request["store"])
        self.assertFalse(request["background"])
        self.assertEqual(request["tools"], [])
        self.assertEqual(request["max_output_tokens"], 512)
        self.assertTrue(request["text"]["format"]["strict"])
        self.assertNotIn("DO_NOT_SEND", request["input"])
        self.assertEqual(json.loads(request["input"])["verified_study"]["scope"], "synthetic")

    def test_sdk_rejects_tampered_fixture_before_client_creation(self):
        modules, sdk, _, _ = self.sdk_fixture(None)
        packet = agent.investigate("terrain")
        packet["study"]["baseline"] = -1
        with patch.dict("sys.modules", modules), patch.dict("os.environ", OPENAI_API_KEY="test"):
            with self.assertRaisesRegex(ValueError, "verified fixture"):
                agent.sdk_model_choice(packet, "example")
        sdk.OpenAI.assert_not_called()

    def test_sdk_requires_own_key_no_xai_fallback(self):
        modules, sdk, _, _ = self.sdk_fixture(None)
        with patch.dict("sys.modules", modules), patch.dict(
                "os.environ", OPENAI_API_KEY="", XAI_API_KEY="xai-test"):
            with self.assertRaisesRegex(ValueError, "OPENAI_API_KEY"):
                agent.sdk_model_choice(agent.investigate("terrain"), "example")
        sdk.OpenAI.assert_not_called()

    def test_sdk_rejects_incomplete_refused_and_unlisted_outputs(self):
        from types import SimpleNamespace as N
        def message(*parts):
            return N(type="message", role="assistant", status="completed", content=list(parts))
        def text(value):
            return N(type="output_text", text=value)
        cases = [
            N(status="incomplete", output=[]),
            N(status="completed", output=[message(N(type="refusal"))]),
            N(status="completed", output=[N(type="function_call")]),
            N(status="completed", output=[message(text('{"tool":"execute"}'))]),
            N(status="completed", output=[message(text('{"tool":"combined","order":1}'))]),
            N(status="completed", output=[message(text('[]'))]),
            N(status="completed", output=[message(text('{"tool":"combined"}'), text('{}'))]),
        ]
        for response in cases:
            with self.subTest(response=response):
                modules, _, _, client = self.sdk_fixture(response)
                with patch.dict("sys.modules", modules), patch.dict("os.environ", OPENAI_API_KEY="test"):
                    with self.assertRaises(ValueError):
                        agent.sdk_model_choice(agent.investigate("terrain"), "example")
                client.responses.create.assert_called_once()
