# KSEB Electrical Master (stage 1)

## Run on your laptop
    pip install -r requirements.txt
    streamlit run app.py

## Deploy
1. Create a private GitHub repository, then in this folder:

       git init && git add . && git commit -m "Stage 1"
       git branch -M main
       git remote add origin <your repo URL>
       git push -u origin main

2. In Supabase, create a project and copy the **Session pooler** connection string.
3. At share.streamlit.io, create an app from the repo with main file `app.py`, and add these Secrets:

       DATABASE_URL = "postgresql://..."
       APP_PASSWORD = "choose-one"
       GEMINI_API_KEY = "..."
       GEMINI_MODEL = "a model name from Google AI Studio"

4. On the iPhone, open the app in Safari, then Share > Add to Home Screen. Choose Mobile view.
   The view choice is shared by all your devices.

Updating: `git commit` and `git push`. Data stays in Supabase.
