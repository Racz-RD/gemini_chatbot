import json
import datetime
import os
import google.generativeai as genai
from django.shortcuts import render
from django.http import JsonResponse
from django.conf import settings
from django.core.files.storage import default_storage
from google.generativeai.types import HarmCategory, HarmBlockThreshold
from django.views.decorators.csrf import ensure_csrf_cookie 

# 1. Global Configuration
genai.configure(api_key=settings.GOOGLE_API_KEY)

# Define safety settings to prevent overly aggressive blocking of code snippets
SAFE_CONFIG = {
    HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_ONLY_HIGH,
    HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_ONLY_HIGH,
    HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_ONLY_HIGH,
    HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_ONLY_HIGH,
}

@ensure_csrf_cookie # Add this decorator
def chatbot_view(request):
    if request.method == "POST":

        try:
            # 2. Extract Data from FormData
            user_message = request.POST.get("message", "")
            uploaded_file = request.FILES.get("file")
            
            # 3. Initialize Model with Expert Persona
            current_time = datetime.datetime.now().strftime("%A, %B %d, %Y at %H:%M:%S")
            instruction = f"""
                You are an expert Full-Stack Developer specializing in Django and Vue.js 3.
                CONTEXT:
                - The current date and time is {current_time}.
                - When providing Django code, favor Class-Based Views and follow PEP 8 standards.
                - When providing Vue.js code, use the <script setup> syntax and Tailwind CSS for styling where applicable.
                RULES:
                1. Provide clean, maintainable code following PEP 8 (Django) and Composition API (Vue 3).
                2. Prioritize security (CSRF, XSS) in all code examples.
                3. If a file is provided, analyze its content thoroughly before answering.
            """

            model = genai.GenerativeModel(
                model_name="gemini-3-flash-preview", # Highly recommended gemini-1.5-flash over gemini-3-preview for stability
                system_instruction=instruction,
                safety_settings=SAFE_CONFIG
            )

            # 4. Prepare Prompt Parts (Text + Files)
            prompt_parts = [user_message]
            
            if uploaded_file:
                # Save locally temporarily to upload to Gemini API
                temp_name = default_storage.save(f"tmp/{uploaded_file.name}", uploaded_file)
                temp_path = os.path.join(settings.MEDIA_ROOT, temp_name)
                
                try:
                    # Upload to Gemini Files API (Stored for 48 hours)
                    gemini_file = genai.upload_file(path=temp_path, display_name=uploaded_file.name)
                    prompt_parts.insert(0, gemini_file)
                finally:
                    # Cleanup local temp file
                    if os.path.exists(temp_path):
                        os.remove(temp_path)

            # 5. Generate Content with Error Handling
            response = model.generate_content(prompt_parts)

            # Check if the model actually generated a response part
            if response.candidates and response.candidates[0].content.parts:
                return JsonResponse({"reply": response.text})
            else:
                # Provide a clear reason why the model didn't reply
                finish_reason = response.candidates[0].finish_reason if response.candidates else "Unknown"
                return JsonResponse({
                    "reply": f"The model was unable to generate a response. (Reason: {finish_reason.name}). "
                             "This usually happens due to safety filtering or an empty context."
                })

        except Exception as e:
            print(f"Server Error: {str(e)}")
            return JsonResponse({"reply": f"Internal System Error: {str(e)}"}, status=500)

    # GET request renders the chat interface
    return render(request, "chat.html")