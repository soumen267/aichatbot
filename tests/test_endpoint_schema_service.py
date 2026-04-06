import unittest

from app.services.endpoint_schema_service import EndpointSchemaService


class EndpointSchemaServiceTests(unittest.TestCase):
    def setUp(self):
        self.service = EndpointSchemaService()

    def test_order_refund_query_returns_code_example(self):
        answer = self.service.answer_structured_query("Show order refund API in php")

        self.assertIsNotNone(answer)
        self.assertIn("https://YOUR_APPKEY.sticky.io/api/order_refund", answer)
        self.assertIn("curl_init", answer)

    def test_3d_redirect_alias_maps_to_real_api(self):
        endpoint = self.service.extract_endpoint_from_query("Show 3d redirect API in php")
        answer = self.service.answer_structured_query("Show 3d redirect API in php")

        self.assertEqual(endpoint, "/api/three_d_redirect")
        self.assertIsNotNone(answer)
        self.assertIn("https://YOUR_APPKEY.sticky.io/api/three_d_redirect", answer)

    def test_3d_verify_returns_documentation_response(self):
        answer = self.service.answer_structured_query("Show 3d verify API in php")

        self.assertIsNotNone(answer)
        self.assertIn("documentation topic", answer)
        self.assertIn("#3d_verify", answer)

    def test_code_definitions_returns_reference_content(self):
        answer = self.service.answer_structured_query("Show documentation for Code Definitions")

        self.assertIsNotNone(answer)
        self.assertIn("# Code Definitions", answer)
        self.assertIn("## Response Codes", answer)
        self.assertIn("`100` - Success", answer)


if __name__ == "__main__":
    unittest.main()
