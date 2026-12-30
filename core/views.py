import json
import os
import re
from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from dotenv import load_dotenv

# Try importing Google GenAI; if missing or misconfigured, fallback handles it
try:
    from google import genai
    from google.genai import types
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False

from .models import Project
from .forms import ContactForm
from .data.projects import DEFAULT_PROJECTS

load_dotenv()

# Gemini Client Initialization
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
client = None
if GENAI_AVAILABLE and GEMINI_API_KEY:
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
    except Exception as e:
        print(f"Gemini Init Warning: {e}")
        client = None


def home(request):
    try:
        db_projects = list(Project.objects.all())
    except Exception:
        db_projects = []

    projects = db_projects if db_projects else DEFAULT_PROJECTS
    return render(request, 'home.html', {'projects': projects})


def about(request):
    return render(request, 'about.html')


def resume(request):
    return render(request, 'resume.html')


def contact(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Message sent successfully! Abhishek will connect with you soon.')
            return redirect('contact')
        else:
            messages.error(request, 'Please check your inputs and try again.')
    else:
        form = ContactForm()
    return render(request, 'contact.html', {'form': form})


def get_permanent_portfolio_reply(message):
    """
    PERMANENT FAIL-SAFE ENGINE:
    Google API fail hone par ye engine 100% reliable smart answer dega.
    Visitor ya recruiter ko kabhi error screen nahi dikhegi.
    """
    msg = message.lower().strip()

    # 1. Greetings
    if any(k in msg for k in ['hi', 'hello', 'hey', 'namaste', 'kaun', 'who are you', 'intro', 'about']):
        return "Hi! I am Abhishek Sharma's AI assistant. Abhishek is a Python/Django Full-Stack Developer specializing in scalable web apps and REST APIs. How can I help you today?"

    # 2. Tech Stack & Skills
    if any(k in msg for k in ['skill', 'stack', 'tech', 'language', 'python', 'django', 'backend', 'frontend', 'database']):
        return "Abhishek's core tech stack includes Python, Django, Django REST Framework (DRF), SQL/PostgreSQL, Tailwind CSS, JavaScript, and Docker basics."

    # 3. Projects
    if any(k in msg for k in ['project', 'work', 'build', 'portfolio', 'cms', 'ecommerce', 'tracker']):
        return "Abhishek has built solid projects: 1) Full-Stack Django E-Commerce, 2) Role-Based Multi-Author CMS & Blog, 3) RESTful API Task Tracker with JWT Auth, and 4) Security Risk & Incident Tracking Portal."

    # 4. Contact & Hiring
    if any(k in msg for k in ['contact', 'email', 'hire', 'phone', 'call', 'number', 'reach', 'message']):
        return "You can reach Abhishek directly at Mex3yoursis@gmail.com or call at +91 7018874881. You can also send a direct message via the Contact page!"

    # 5. Education
    if any(k in msg for k in ['education', 'college', 'degree', 'study', 'lpu', 'university', 'qualification']):
        return "Abhishek is pursuing his B.Sc in Information Technology from Lovely Professional University (LPU), graduating in 2026."

    # 6. Resume / Experience
    if any(k in msg for k in ['resume', 'cv', 'experience', 'intern', 'job']):
        return "Abhishek is actively looking for Python/Django Backend Developer and Full-Stack Internships. Check out the Resume tab on the navbar to view full credentials!"

    # Default Smart Fallback
    return "I am Abhishek's AI portfolio assistant. You can ask me about Abhishek's technical skills, core projects, education, or how to get in touch with him!"


@csrf_exempt
def gemini_chatbot_api(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    try:
        data = json.loads(request.body)
        user_message = data.get('message', '').strip()

        if not user_message:
            return JsonResponse({'reply': 'Please type a message!'})

        # 1. External AI Model Call
        if client:
            bot_rules = """
            You are a smart, professional, witty, and friendly AI assistant for Abhishek Sharma's portfolio website. 
            Answer naturally and concisely in 2-3 sentences. Never output markdown asterisks or code formatting.
            Abhishek's Details:
- Role: Python / Django Full-Stack Developer
- Education: B.Sc IT from Lovely Professional University (2023-2026)
- Core Skills: Python, Django, REST APIs, SQL, Tailwind CSS, JavaScript
- Projects: Django E-Commerce, Multi-Author CMS, REST API Task Tracker, Security Incident Portal
- Contact: Mex3yoursis@gmail.com | +91 7018874881
            """

            try:
                response = client.models.generate_content(
                    model='gemini-3.6-flash',
                    contents=user_message,
                    config=types.GenerateContentConfig(
                        system_instruction=bot_rules,
                        temperature=0.6
                    )
                )
                if response and response.text:
                    return JsonResponse({'reply': response.text.strip()})
            except Exception as api_err:
                # Log error on server for debugging, but DO NOT show error to user
                print(f"⚠️ Gemini API failed: {api_err}. Switching to Fail-Safe Engine.")

        # 2. Fail-Safe Engine (Triggered if API fails, key expires, or model depreciates)
        reliable_reply = get_permanent_portfolio_reply(user_message)
        return JsonResponse({'reply': reliable_reply})

    except Exception as e:
        print(f"🔥 Chatbot Request Error: {e}")
        reliable_reply = get_permanent_portfolio_reply(user_message if 'user_message' in locals() else '')
        return JsonResponse({'reply': reliable_reply})