I Love You · 114 Languages
Abhi (abhishekk-1804) · 2026

------------------------------------------------------------
WHAT'S INSIDE
------------------------------------------------------------
  i_love_you_abhi_fast.py   recommended: 60 FPS cached edition with
                            lifted chrome lighting, radial backlight,
                            floating bokeh particles, and MP4 export
  i_love_you_abhi_100.py    live CPU-rendered edition with backlight
                            and heartbeat pulse
  i_love_you_abhi.py        minimal custom-signed edition
  i_love_you.py             original base artwork
  sprites/                  "I love you" in 114 languages, one image
                            per phrase (plus phrases.json)
  requirements.txt          Python libraries (numpy, pygame-ce, opencv-python)
  HOW_IT_WORKS.txt          how the artwork is made, step by step
  LICENSE.txt               terms of use
  tools/                    optional: script that drew the phrase images

------------------------------------------------------------
HOW TO RUN
------------------------------------------------------------
1. Install Python 3.10 - 3.13 (https://www.python.org).
   Tip: use a fresh virtual environment to avoid clashes:
     python -m venv venv
     Windows (PowerShell):  .\venv\Scripts\Activate.ps1
     Windows (CMD):         venv\Scripts\activate
     macOS / Linux:         source venv/bin/activate

2. Install the libraries:
     pip install -r requirements.txt

3. Run the artwork:
     python i_love_you_abhi_fast.py

   (First run caches 120 rotation frames to a local zip once; every
   launch after that opens straight into smooth 60 FPS playback.)

------------------------------------------------------------
CONTROLS (i_love_you_abhi_fast.py)
------------------------------------------------------------
  Mouse drag    spin the heart manually
  Up / Down     increase / decrease rotation speed
  Space         pause / resume
  R             replay the typing intro
  S             save a screenshot (PNG) next to the file
  V             export a 60 FPS video loop (MP4)
  Esc           quit

------------------------------------------------------------
TESTED ON
------------------------------------------------------------
  Tested:       Windows 11 + Python 3.13 (fresh virtual environment)
  Expected:     Python 3.10 - 3.12, macOS, Linux

------------------------------------------------------------
PLEASE NOTE
------------------------------------------------------------
- This is the live artwork running locally (not a pre-recorded video).
- Phrases are pre-rendered images so scripts like Kannada, Hindi,
  Tamil, Telugu, Malayalam, Bengali, Arabic, and Japanese stay sharp.
  To edit them, update PHRASES in tools/make_phrases.py and run it
  (needs: pip install playwright, then: playwright install chromium).
- Customized and performance-optimized by Abhishek K (abhishekk-1804).
- Free for personal projects. Please don't sell it or claim the
  original artwork as your own. See LICENSE.txt.
