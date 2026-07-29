import unittest
from unittest.mock import MagicMock
from openai import InternalServerError
from httpx import Response, Request

from Agents.CodingAgent.config.config import safe_llm_invoke


class TestLLMRetry(unittest.TestCase):

    def test_safe_llm_invoke_retries_on_504(self):
        mock_llm = MagicMock()
        mock_response = MagicMock()
        
        req = Request("POST", "https://integrate.api.nvidia.com/v1")
        resp = Response(504, request=req)
        err = InternalServerError("Error code: 504", response=resp, body=None)

        # Fail on call 1 with 504, succeed on call 2
        mock_llm.invoke.side_effect = [err, mock_response]

        res = safe_llm_invoke(mock_llm, ["hello"], retries=3, initial_delay=0.01)
        self.assertEqual(res, mock_response)
        self.assertEqual(mock_llm.invoke.call_count, 2)


if __name__ == "__main__":
    unittest.main()
