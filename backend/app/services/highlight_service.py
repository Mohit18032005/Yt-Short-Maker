import json
import os
from openai import OpenAI
import google.generativeai as genai
from app.config import settings

class HighlightService:
    @staticmethod
    def detect_highlights(transcript_data: dict) -> list[dict]:
        """
        Uses an LLM (Gemini or OpenAI) to analyze the transcript and find engaging shorts segments.
        Returns a list of dicts with start, end, title, hook_score, and reason.
        """
        api_key_gemini = settings.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY")
        api_key_openai = settings.OPENAI_API_KEY or os.getenv("OPENAI_API_KEY")
        
        # Format transcript into a readable string for the model
        full_transcript = transcript_data.get("text", "")
        segments = transcript_data.get("segments", [])
        
        # If there are no segments, we can't find highlights
        if not segments:
            return []

        # Construct transcript map with timestamps
        transcript_str = ""
        for seg in segments:
            transcript_str += f"[{seg['start']:.2f}s - {seg['end']:.2f}s] {seg['text']}\n"

        prompt = f"""
You are an expert viral video editor and social media growth strategist. Analyze the transcript below and identify the most engaging segments (between 10 and 60 seconds each) that would make excellent stand-alone YouTube Shorts or Instagram Reels.

Your goal is to extract AT LEAST 10 to 12 separate high-potential clips from this transcript. If necessary, segments can overlap to capture different hooks or narratives.

Look for:
- Strong hook openings (first 3 seconds) that demand attention
- Energetic punchlines, emotional peaks, or key educational insights
- Self-contained stories or listicles

Here is the transcript:
{transcript_str}

Respond strictly with a JSON object containing a "clips" array. Each clip must have:
- "start": float (the start timestamp of the clip in seconds)
- "end": float (the end timestamp of the clip in seconds)
- "title": string (a catchy, viral-style title with emojis)
- "hook_score": integer (rating from 1 to 10 of how strong the opening hook is)
- "reason": string (a short explanation of why this segment was selected)
- "caption": string (a punchy, engaging description/caption designed for YouTube Shorts or Instagram Reels, written in an exciting, readable format with line breaks)
- "hashtags": string (a list of 5-8 trending hashtags separated by spaces)

Example JSON structure:
{{
  "clips": [
    {{
      "start": 0.0,
      "end": 14.5,
      "title": "Build a $1M Startup (No VC Needed!) 💸",
      "hook_score": 9,
      "reason": "Starts immediately with a highly compelling promise: making $1M without VC funding.",
      "caption": "WANT TO BUILD A MILLION-DOLLAR STARTUP? 🚀\n\nYou don't need venture capital. You don't need a massive team. You just need a high-margin problem and organic traffic. Here's exactly how bootstrappers are doing it in 2026! 👇",
      "hashtags": "#startup #bootstrapping #business #founder #solopreneur #entrepreneur"
    }}
  ]
}}
"""

        # Try Gemini first if available (preferred for this workspace)
        if api_key_gemini:
            print("Using Gemini API for highlight detection...")
            try:
                genai.configure(api_key=api_key_gemini)
                model = genai.GenerativeModel('gemini-1.5-flash')
                response = model.generate_content(
                    prompt,
                    generation_config={"response_mime_type": "application/json"}
                )
                data = json.loads(response.text)
                return data.get("clips", [])
            except Exception as e:
                print(f"Gemini API execution failed: {e}. Trying OpenAI as fallback...")

        # Try OpenAI if available
        if api_key_openai:
            print("Using OpenAI API for highlight detection...")
            try:
                client = OpenAI(api_key=api_key_openai)
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[{"role": "user", "content": prompt}],
                    response_format={"type": "json_object"}
                )
                content = response.choices[0].message.content
                data = json.loads(content)
                return data.get("clips", [])
            except Exception as e:
                print(f"OpenAI API execution failed: {e}. Falling back to mocks.")

        # Fallback Mock highlights (aligned with our mock transcription, expanded to 10+ clips)
        print("No API keys configured or APIs failed. Falling back to mock highlights (10 clips).")
        return [
            {
                "start": 12.0,
                "end": 22.0,
                "title": "Build a $1M Startup (Without VC Money!) 💸",
                "hook_score": 9,
                "reason": "Captures a viral opening statement explaining that modern startups do not need venture capital to hit $1M ARR.",
                "caption": "STOP chasing VC funding! 🛑 Here is how you can bootstrap your way to $1M in recurring revenue starting from absolute zero. The rules of business have changed, and you have the power to grow on your own terms. 👇",
                "hashtags": "#startup #bootstrapping #business #founder #entrepreneur #nocode"
            },
            {
                "start": 85.0,
                "end": 105.0,
                "title": "Bootstrap to $1 Million recurring! 🚀",
                "hook_score": 8,
                "reason": "Examines the exact business setup structure required to reach $1,000,000 bootstrapped.",
                "caption": "Building a bootstrapped startup is a superpower. 💥 Get to $1,000,000 in ARR by focusing on margins and customers rather than pitch decks and investor meetings. Here's the plan!",
                "hashtags": "#saas #bootstrapped #indiehackers #hustle #growth"
            },
            {
                "start": 175.0,
                "end": 200.0,
                "title": "Venture Capital vs. Bootstrapping 🥊",
                "hook_score": 8,
                "reason": "Compares investor timelines against independent self-growth, appealing directly to founders.",
                "caption": "Venture capital comes with strings attached. ⛓️ Bootstrapping gives you absolute freedom. Learn how to launch your startup without giving away half of your company on day one.",
                "hashtags": "#finance #venturecapital #equity #ownership #freedom"
            },
            {
                "start": 260.0,
                "end": 285.0,
                "title": "The Golden Rule of SaaS: High-Margin 💰",
                "hook_score": 9,
                "reason": "Explains why bootstrappers must build high-margin products to survive self-funding phases.",
                "caption": "You can't bootstrap a low-margin business. 💡 If you want to survive without investor money, your margins must be massive. Find high-margin problems that people are willing to pay premiums to solve.",
                "hashtags": "#businessstrategy #pricing #value #margin #startupadvice"
            },
            {
                "start": 340.0,
                "end": 365.0,
                "title": "Rule #1: Focus on High-Margin Problems 🎯",
                "hook_score": 8,
                "reason": "Detailing why target filtering is critical when seeking a business idea.",
                "caption": "First rule of bootstrapping: Target high-margin problems! 💎 Learn how to filter your business ideas so you only build things that make money from day one.",
                "hashtags": "#ideas #businessrules #mindset #entrepreneurship #saas"
            },
            {
                "start": 420.0,
                "end": 445.0,
                "title": "Stop Coding. Talk to Customers! 🗣️",
                "hook_score": 9,
                "reason": "Highlights the critical error of coding features before validating demand.",
                "caption": "Coding is easy, validation is hard. 💻 Stop building in a vacuum. Talk to real customers and secure commitments before writing a single line of code. Save months of wasted work!",
                "hashtags": "#validation #leanstartup #nocode #programming #startupmistakes"
            },
            {
                "start": 510.0,
                "end": 535.0,
                "title": "Validate Your Business Idea First! ✅",
                "hook_score": 8,
                "reason": "Explains customer pre-selling scripts to check if an idea is viral.",
                "caption": "How do you know if your startup idea actually works? 🤔 Simple. You validate it with real users. Here is the exact validation script to use before you write any code.",
                "hashtags": "#productdesign #agile #lean #customervalidation #growthhacking"
            },
            {
                "start": 600.0,
                "end": 625.0,
                "title": "Writing Code is a Trap! 🪤",
                "hook_score": 9,
                "reason": "Combines a contrarian statement to hook engineers and software developers.",
                "caption": "Writing code before validating is the ultimate trap for tech founders. 🪤 Here is why you should focus on pre-selling and mockups before you spin up your server.",
                "hashtags": "#developers #founderadvice #indiehackers #techstartups #product"
            },
            {
                "start": 690.0,
                "end": 715.0,
                "title": "Double Down on Organic Video 📈",
                "hook_score": 9,
                "reason": "Highlights how short-form content drives thousands of free signups.",
                "caption": "Paid ads are too expensive for bootstrappers. 💸 The solution? Double down on organic video content! Learn how to use short-form content to drive thousands of signups for free.",
                "hashtags": "#videomarketing #shorts #reels #contentstrategy #organicgrowth"
            },
            {
                "start": 780.0,
                "end": 805.0,
                "title": "Use YouTube Shorts to Scale For Free! 🎥",
                "hook_score": 8,
                "reason": "Details YouTube and Instagram algorithms and how they can be leveraged.",
                "caption": "YouTube Shorts and Instagram Reels are the ultimate cheat code for bootstrapped founders in 2026. 🤫 Here is how to create high-retention clips that sell your product while you sleep.",
                "hashtags": "#marketing #digitalmarketing #contentcreator #growth #scale"
            }
        ]

