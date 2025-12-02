import os
import random
import time
import base64
import requests
import google.generativeai as genai
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO
import tweepy

# --- 1. LOAD SECRETS ---
GEMINI_KEY = os.environ["GEMINI_API_KEY"]
IMGBB_KEY = os.environ["IMGBB_API_KEY"]
FB_PAGE_ID = os.environ["FB_PAGE_ID"]
FB_TOKEN = os.environ["FB_PAGE_TOKEN"]
IG_ID = os.environ["IG_USER_ID"]
LI_TOKEN = os.environ["LI_ACCESS_TOKEN"]
LI_URN = os.environ["LI_URN_ID"]
TW_KEY = os.environ["TW_CONSUMER_KEY"]
TW_SECRET = os.environ["TW_CONSUMER_SECRET"]
TW_ACCESS = os.environ["TW_ACCESS_TOKEN"]
TW_ACCESS_SECRET = os.environ["TW_ACCESS_SECRET"]

# --- 2. CONFIG ---
COMPANY = "Carlift Service"
WEBSITE = "www.carliftservice.ae"
LOGO_URL = "https://carliftservice.ae/wp-content/uploads/2025/10/carlift-green.png"

genai.configure(api_key=GEMINI_KEY)

# --- 3. GENERATE CONTENT ---
def get_content():
    print("🤖 Generating Smart Content...")
    topics = [
        "Luxury Airport Transfer Dubai", 
        "Dubai to Abu Dhabi Car Lift", 
        "Professional Chauffeur Service", 
        "Safe Daily Commute Dubai",
        "Late Night Airport Pickup"
    ]
    topic = random.choice(topics)
    
    try:
        model = genai.GenerativeModel('gemini-pro')
        prompt = f"""
        Act as a Social Media Manager for '{COMPANY}' in Dubai.
        Write a post about: {topic}.
        
        RULES:
        1. DO NOT use the word 'Taxi' or 'Cab'. Use 'Luxury Ride', 'Car Lift', 'Transfer'.
        2. Tone: Professional, Premium, Trustworthy.
        
        FORMAT: SLOGAN | CAPTION | HASHTAGS
        """
        res = model.generate_content(prompt)
        return res.text.split('|')
    except:
        return ["Travel in Style", f"Book your premium ride today at {WEBSITE}", "#Carlift #Dubai"]

# --- 4. GENERATE IMAGE (POLLINATIONS + UNSPLASH FALLBACK) ---
def get_image():
    print("⚡ Generating Image...")
    seed = random.randint(1, 999999)
    # AI Try
    try:
        url = f"https://image.pollinations.ai/prompt/luxury%20black%20lexus%20car%20dubai%20road%20cinematic%208k?width=1280&height=720&seed={seed}&nologo=true"
        resp = requests.get(url, timeout=15)
        if resp.status_code == 200:
            print("✅ AI Image Created!")
            return Image.open(BytesIO(resp.content))
    except:
        print("⚠️ AI busy, trying backup...")
    
    # Backup Try (Unsplash)
    try:
        backup_url = "https://images.unsplash.com/photo-1549317661-bd32c8ce0db2?w=1280&q=80"
        return Image.open(BytesIO(requests.get(backup_url).content))
    except:
        return None

# --- 5. BRANDING ---
def apply_branding(img):
    img = img.convert("RGBA")
    width, height = img.size
    draw = ImageDraw.Draw(img)
    
    # Strip
    draw.rectangle([(0, height - 100), (width, height)], fill=(0, 60, 40, 230))
    # Text
    try:
        font = ImageFont.load_default()
        text = f"{COMPANY}  |  {WEBSITE}"
        draw.text((width/2 - 100, height - 60), text, fill="white")
    except: pass
    
    # Logo
    try:
        logo = Image.open(BytesIO(requests.get(LOGO_URL).content)).convert("RGBA")
        target_w = int(width * 0.15)
        ratio = logo.height / logo.width
        logo = logo.resize((target_w, int(target_w * ratio)))
        img.paste(logo, (width - target_w - 30, 30), logo)
    except: pass
    
    return img.convert("RGB")

# --- 6. POSTING FUNCTIONS ---
def post_everything(image, slogan, caption, hashtags):
    full_caption = f"{slogan}\n\n{caption}\n\n🌐 {WEBSITE}\n\n{hashtags}"
    
    # A. Host Image
    print("☁️ Uploading Image...")
    img_byte_arr = BytesIO()
    image.save(img_byte_arr, format='JPEG')
    payload = {"key": IMGBB_KEY, "image": base64.b64encode(img_byte_arr.getvalue())}
    
    try:
        res = requests.post("https://api.imgbb.com/1/upload", payload)
        img_url = res.json()['data']['url']
    except:
        print("❌ Image Hosting Failed. Aborting.")
        return

    # B. Facebook
    try:
        requests.post(f"https://graph.facebook.com/{FB_PAGE_ID}/photos", 
                      data={'url': img_url, 'message': full_caption, 'access_token': FB_TOKEN})
        print("✅ Posted to Facebook")
    except Exception as e: print(f"❌ FB Failed: {e}")

    # C. Instagram
    try:
        r = requests.post(f"https://graph.facebook.com/v19.0/{IG_ID}/media", 
                          data={'image_url': img_url, 'caption': full_caption, 'access_token': FB_TOKEN})
        if r.status_code == 200:
            creation_id = r.json()['id']
            time.sleep(5)
            requests.post(f"https://graph.facebook.com/v19.0/{IG_ID}/media_publish", 
                          data={'creation_id': creation_id, 'access_token': FB_TOKEN})
            print("✅ Posted to Instagram")
        else: print(f"❌ Insta Error: {r.text}")
    except: print("❌ Insta Failed")

    # D. LinkedIn
    try:
        headers = {'Authorization': f'Bearer {LI_TOKEN}', 'Content-Type': 'application/json'}
        data = {
            "author": LI_URN,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {"text": full_caption},
                    "shareMediaCategory": "IMAGE",
                    "media": [{"status": "READY", "originalUrl": img_url}]
                }
            },
            "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"}
        }
        requests.post("https://api.linkedin.com/v2/ugcPosts", headers=headers, json=data)
        print("✅ Posted to LinkedIn")
    except: print("❌ LinkedIn Failed")

    # E. Twitter
    try:
        auth = tweepy.OAuthHandler(TW_KEY, TW_SECRET)
        auth.set_access_token(TW_ACCESS, TW_ACCESS_SECRET)
        api = tweepy.API(auth)
        
        # Save temp for Twitter
        image.save("temp_tweet.jpg")
        media = api.media_upload("temp_tweet.jpg")
        
        client = tweepy.Client(consumer_key=TW_KEY, consumer_secret=TW_SECRET, 
                               access_token=TW_ACCESS, access_token_secret=TW_ACCESS_SECRET)
        client.create_tweet(text=full_caption, media_ids=[media.media_id])
        print("✅ Posted to Twitter")
    except Exception as e: print(f"❌ Twitter Failed: {e}")

# --- MAIN ---
if __name__ == "__main__":
    slogan, cap, tags = get_content()
    raw_img = get_image()
    if raw_img:
        final_img = apply_branding(raw_img)
        post_everything(final_img, slogan, cap, tags)
    else:
        print("❌ Image Gen Failed")
