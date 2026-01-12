# tests.py
import os
from unittest.mock import patch, MagicMock
from django.test import TestCase, Client
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from django.conf import settings

class ChatbotViewTests(TestCase):
    def setUp(self):
        # FIX: Initialize the client with enforce_csrf=True to simulate real production security
        self.client = Client(enforce_csrf=True)
        self.url = reverse('chatbot_view') 

    def test_get_request_renders_template(self):
        """Test that GET request returns the chat interface and sets CSRF cookie."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "chat.html")
        # Verify the cookie is sent back to the browser
        self.assertTrue(response.cookies.get(settings.CSRF_COOKIE_NAME))

    @patch('google.generativeai.GenerativeModel.generate_content')
    def test_post_message_success(self, mock_generate):
        """Test successful text-only chat interaction with CSRF."""
        mock_response = MagicMock()
        mock_response.text = "Hello! I am your Django expert."
        mock_response.candidates = [MagicMock()]
        mock_response.candidates[0].content.parts = [MagicMock()]
        mock_generate.return_value = mock_response

        # FIX: Fetch the page first to get a CSRF token
        self.client.get(self.url)
        
        # FIX: Pass the token in the POST request
        response = self.client.post(
            self.url, 
            {'message': 'Hi there'},
            HTTP_X_CSRFTOKEN=self.client.cookies['csrftoken'].value
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['reply'], "Hello! I am your Django expert.")

    @patch('google.generativeai.upload_file')
    @patch('google.generativeai.GenerativeModel.generate_content')
    def test_post_with_file_upload(self, mock_generate, mock_upload):
        """Test chat interaction with a file attachment and CSRF."""
        mock_upload.return_value = MagicMock(display_name="test.txt")
        mock_response = MagicMock()
        mock_response.text = "I analyzed your file."
        mock_response.candidates = [MagicMock()]
        mock_response.candidates[0].content.parts = [MagicMock()]
        mock_generate.return_value = mock_response

        test_file = SimpleUploadedFile("test.txt", b"file content", content_type="text/plain")

        # Get token
        self.client.get(self.url)

        response = self.client.post(
            self.url, 
            {'message': 'What is in this file?', 'file': test_file},
            HTTP_X_CSRFTOKEN=self.client.cookies['csrftoken'].value
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("analyzed", response.json()['reply'])
        
        # Verify cleanup
        temp_path = os.path.join(settings.MEDIA_ROOT, "tmp/test.txt")
        self.assertFalse(os.path.exists(temp_path))

    @patch('google.generativeai.GenerativeModel.generate_content')
    def test_gemini_safety_block(self, mock_generate):
        """Test behavior when Gemini blocks content due to safety settings."""
        mock_response = MagicMock()
        mock_response.candidates = [MagicMock()]
        mock_response.candidates[0].content.parts = []
        mock_response.candidates[0].finish_reason.name = "SAFETY"
        mock_generate.return_value = mock_response

        self.client.get(self.url)
        response = self.client.post(
            self.url, 
            {'message': 'Something restricted'},
            HTTP_X_CSRFTOKEN=self.client.cookies['csrftoken'].value
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("unable to generate a response", response.json()['reply'])
        self.assertIn("SAFETY", response.json()['reply'])