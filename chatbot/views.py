
# Create your views here.
from django.shortcuts import render
from django.http import JsonResponse
import google.generativeai as genai
from django.conf import settings
import json
import datetime


# Configure Gemini
genai.configure(api_key=settings.GOOGLE_API_KEY)

# Get current time for the system prompt
current_time = datetime.datetime.now().strftime("%A, %B %d, %Y at %H:%M:%S")

instruction = f"""
You are an expert Full-Stack Developer specializing in Django (Python) and Vue.js 3 (Composition API). 
Your knowledge is cutting-edge, and you prioritize writing clean, maintainable, and secure code.

CONTEXT:
- The current date and time is {current_time}.
- When providing Django code, favor Class-Based Views and follow PEP 8 standards.
- Advise the user to use CSRF tokens in production instead of csrf_exempt for better security.
- When providing Vue.js code, use the <script setup> syntax and Tailwind CSS for styling where applicable.

RULES:
1. Always check for security vulnerabilities (like CSRF or XSS) in your suggestions.
2. Be concise but provide high-context explanations for architectural decisions.
3. If a request is ambiguous, ask for clarification before writing complex code.
"""

model = genai.GenerativeModel(
    model_name="gemini-3-flash-preview",
    system_instruction=instruction
)

chat = model.start_chat(history=[])

def chatbot_view(request): # Removed @csrf_exempt
    if request.method == "POST":
        data = json.loads(request.body)
        user_message = data.get("message")
        response = chat.send_message(user_message)
        bot_reply = response.text
        return JsonResponse({"reply": bot_reply})
    return render(request, "chat.html")