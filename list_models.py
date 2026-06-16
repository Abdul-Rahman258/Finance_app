import google.generativeai as genai
import streamlit as st
import os

# Try to get key from secrets or env
try:
    import toml
    secrets = toml.load(".streamlit/secrets.toml")
    api_key = secrets.get("GEMINI_API_KEY")
except:
    api_key = os.environ.get("GEMINI_API_KEY")

if not api_key:
    print("No API Key found.")
else:
    genai.configure(api_key=api_key)
    try:
        print("Listing models...")
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                print(m.name)
    except Exception as e:
        print(f"Error: {e}")
