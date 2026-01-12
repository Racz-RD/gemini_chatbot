import os
import time
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

class ChatbotFrontendTests(StaticLiveServerTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Setup Chrome in headless mode for CI/CD environments
        options = webdriver.ChromeOptions()
        options.add_argument('--headless')
        cls.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
        cls.driver.implicitly_wait(10)

    @classmethod
    def tearDownClass(cls):
        cls.driver.quit()
        super().tearDownClass()

    def test_vue_app_initialization(self):
        """Verify the Vue app mounts and hides the [v-cloak] elements."""
        self.driver.get(self.live_server_url)
        header = self.driver.find_element(By.TAG_NAME, "h1")
        self.assertEqual(header.text, "Expert Full-Stack AI")

    def test_message_immediate_display(self):
        """Verify user message appears in chat immediately after pressing Enter."""
        self.driver.get(self.live_server_url)
        textarea = self.driver.find_element(By.TAG_NAME, "textarea")
        
        textarea.send_keys("Hello Vue Test")
        textarea.send_keys(Keys.ENTER)

        # Check if the message appears in the chat-box area
        chat_box = self.driver.find_element(By.ID, "chat-box")
        self.assertIn("Hello Vue Test", chat_box.text)

    def test_file_selection_ui(self):
        """Verify the file selection badge appears and can be cleared."""
        self.driver.get(self.live_server_url)
        
        # Create a dummy file for testing
        file_path = os.path.join(os.getcwd(), "test_upload.txt")
        with open(file_path, "w") as f:
            f.write("test content")

        try:
            # Trigger hidden file input
            file_input = self.driver.find_element(By.CSS_SELECTOR, "input[type='file']")
            file_input.send_keys(file_path)

            # Check if the file name badge is visible in Vue
            file_badge = WebDriverWait(self.driver, 5).until(
                EC.visibility_of_element_located((By.XPATH, "//span[contains(text(), 'test_upload.txt')]"))
            )
            self.assertTrue(file_badge.is_displayed())

            # Test clearing the file
            clear_button = self.driver.find_element(By.XPATH, "//button[contains(text(), '✕')]")
            clear_button.click()
            
            # Badge should disappear
            time.sleep(0.5)
            self.assertEqual(len(self.driver.find_elements(By.XPATH, "//span[contains(text(), 'test_upload.txt')]")), 0)
        finally:
            if os.path.exists(file_path):
                os.remove(file_path)

    def test_markdown_rendering(self):
        self.driver.get(self.live_server_url)
        
        # FIX: Access the proxy or setupState to reach 'messages'
        self.driver.execute_script("""
            const el = document.getElementById('app');
            // Accessing the root component instance proxy
            const root = el.__vue_app__._container._vnode.component.proxy;
            
            root.messages.push({
                role: 'bot',
                content: '```python\\nprint("hello")\\n```'
            });
        """)
        
        # Wait for Vue to update the DOM and Highlight.js to run
        code_block = WebDriverWait(self.driver, 5).until(
            EC.presence_of_element_located((By.TAG_NAME, "code"))
        )
        self.assertTrue(code_block.is_displayed())