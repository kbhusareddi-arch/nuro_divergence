"""
NeuroAdapt AI - Smart Attention Detection Learning System
Minimal Backend - Flask + OpenCV + MediaPipe
"""

from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import cv2
import mediapipe as mp
import numpy as np
import base64
from collections import deque
import json
from datetime import datetime
import speech_recognition as sr
import random
import os
import re
import PyPDF2
import io
try:
    from openai import OpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False

app = Flask(__name__)
CORS(app)

# Initialize MediaPipe Face Mesh instead of basic face/pose
mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(
    max_num_faces=1,
    refine_landmarks=True,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)

# Store analysis data
analysis_history = deque(maxlen=100)
# Track continuous streaks for gamification
student_stats = { 'streak': 0, 'highest_streak': 0 }

# Initialize speech recognizer
recognizer = sr.Recognizer()

# Store animation data
animations_data = []

def generate_animation(text):
    """Generate Three.js 3D animation code based on text input"""
    words = text.lower().split()
    
    # Determine animation type
    animation_type = 'cube'
    if any(word in words for word in ['sphere', 'ball', 'round']):
        animation_type = 'sphere'
    elif any(word in words for word in ['pyramid', 'cone']):
        animation_type = 'pyramid'
    elif any(word in words for word in ['plane', 'flat', 'square']):
        animation_type = 'plane'
    
    # Determine colors
    colors = {
        'red': '0xff0000',
        'blue': '0x0000ff',
        'green': '0x00ff00',
        'yellow': '0xffff00',
        'white': '0xffffff',
        'black': '0x000000'
    }
    
    color = '0x0099ff'
    for color_name, color_code in colors.items():
        if color_name in words:
            color = color_code
            break
    
    # Generate animation speed
    speed = 0.01
    if 'fast' in words:
        speed = 0.05
    elif 'slow' in words:
        speed = 0.005
    
    animation_config = {
        'type': animation_type,
        'color': color,
        'speed': speed,
        'rotation': True,
        'scale': 1,
        'description': text
    }
    
    return json.dumps(animation_config)

def generate_chart_code(chart_type, labels, values, title):
    """Generate Chart.js code"""
    if chart_type == 'bar':
        code = f"""
        const ctx = document.getElementById('chartCanvas').getContext('2d');
        if (window.myChart) window.myChart.destroy();
        window.myChart = new Chart(ctx, {{
            type: 'bar',
            data: {{
                labels: {json.dumps(labels)},
                datasets: [{{
                    label: '{title}',
                    data: {json.dumps(values)},
                    backgroundColor: [
                        'rgba(255, 99, 132, 0.7)',
                        'rgba(54, 162, 235, 0.7)',
                        'rgba(255, 206, 86, 0.7)',
                        'rgba(75, 192, 192, 0.7)',
                        'rgba(153, 102, 255, 0.7)'
                    ],
                    borderColor: [
                        'rgba(255, 99, 132, 1)',
                        'rgba(54, 162, 235, 1)',
                        'rgba(255, 206, 86, 1)',
                        'rgba(75, 192, 192, 1)',
                        'rgba(153, 102, 255, 1)'
                    ],
                    borderWidth: 1
                }}]
            }},
            options: {{
                responsive: true,
                scales: {{
                    y: {{
                        beginAtZero: true
                    }}
                }}
            }}
        }});
        """
    elif chart_type == 'line':
        code = f"""
        const ctx = document.getElementById('chartCanvas').getContext('2d');
        if (window.myChart) window.myChart.destroy();
        window.myChart = new Chart(ctx, {{
            type: 'line',
            data: {{
                labels: {json.dumps(labels)},
                datasets: [{{
                    label: '{title}',
                    data: {json.dumps(values)},
                    borderColor: 'rgb(75, 192, 192)',
                    backgroundColor: 'rgba(75, 192, 192, 0.2)',
                    tension: 0.1
                }}]
            }},
            options: {{
                responsive: true,
                plugins: {{
                    title: {{
                        display: true,
                        text: '{title}'
                    }}
                }}
            }}
        }});
        """
    else:  # pie chart
        code = f"""
        const ctx = document.getElementById('chartCanvas').getContext('2d');
        if (window.myChart) window.myChart.destroy();
        window.myChart = new Chart(ctx, {{
            type: 'pie',
            data: {{
                labels: {json.dumps(labels)},
                datasets: [{{
                    data: {json.dumps(values)},
                    backgroundColor: [
                        'rgba(255, 99, 132, 0.7)',
                        'rgba(54, 162, 235, 0.7)',
                        'rgba(255, 206, 86, 0.7)',
                        'rgba(75, 192, 192, 0.7)',
                        'rgba(153, 102, 255, 0.7)'
                    ]
                }}]
            }},
            options: {{
                responsive: true,
                plugins: {{
                    title: {{
                        display: true,
                        text: '{title}'
                    }}
                }}
            }}
        }});
        """
    return code

def decode_image(image_data):
    """Decode base64 image"""
    try:
        image_data = image_data.split(',')[1] if ',' in image_data else image_data
        nparr = np.frombuffer(base64.b64decode(image_data), np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        return img
    except Exception as e:
        print(f"Error decoding image: {e}")
        return None

def analyze_face(img):
    """Detect face, head pose, eye contact, and simple emotion using Face Mesh"""
    h, w, c = img.shape
    rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = face_mesh.process(rgb_img)
    
    # Defaults
    face_detected = False
    eye_contact = 0
    head_position = "center"
    emotion = "none"
    emotion_score = 0
    
    if results.multi_face_landmarks:
        face_detected = True
        landmarks = results.multi_face_landmarks[0].landmark
        
        # 1. Head Pose Estimation (simplified based on nose, eyes, and chin)
        nose_tip = landmarks[1]
        left_eye = landmarks[33]
        right_eye = landmarks[263]
        
        # Check simple horizontal rotation
        face_center_x = (left_eye.x + right_eye.x) / 2
        
        # Detailed Head Pose
        if nose_tip.x < face_center_x - 0.03:
            head_position = "looking right 👀"
        elif nose_tip.x > face_center_x + 0.03:
            head_position = "looking left 👀"
        elif nose_tip.y > left_eye.y + 0.1:
            head_position = "looking down 📱"
        elif nose_tip.y < left_eye.y - 0.05:
            head_position = "looking up ☁️"
        else:
            head_position = "focused straight 🎯"
            
        # 2. Eye Contact (Iris detection)
        # 468 = left iris center, 473 = right iris center (approx)
        if len(landmarks) > 473:
            l_iris = landmarks[468]
            r_iris = landmarks[473]
            
            # Distance from center of eye bounds. Simplified:
            # If irises are near the center of the screen, good contact.
            avg_iris_x = (l_iris.x + r_iris.x) / 2
            avg_iris_y = (l_iris.y + r_iris.y) / 2
            
            if 0.35 < avg_iris_x < 0.65 and 0.35 < avg_iris_y < 0.65:
                eye_contact = 90  # Direct eye contact
            elif 0.2 < avg_iris_x < 0.8:
                eye_contact = 60  # Wandering
            else:
                eye_contact = 20  # Far off
        else:
            # Fallback if iris landmarks aren't available
            if head_position == "focused straight 🎯":
                eye_contact = 80
            else:
                eye_contact = 30
                
        # 3. Emotion / Expressions (Simplified via mouth and eyebrows)
        mouth_top = landmarks[13]
        mouth_bottom = landmarks[14]
        mouth_left = landmarks[61]
        mouth_right = landmarks[291]
        
        mouth_height = mouth_bottom.y - mouth_top.y
        mouth_width = mouth_right.x - mouth_left.x
        
        # Very basic heuristics for fun detection
        if mouth_height > 0.06:
            emotion = "Surprised 😲 / Talking 🗣️"
            emotion_score = 80
        elif mouth_width > 0.12:
            emotion = "Smiling ✨"
            emotion_score = 95
        else:
            emotion = "Concentrating 🤔"
            emotion_score = 75
            
        # If head is turned away, drop scores
        if "looking" in head_position and "straight" not in head_position:
            eye_contact = max(0.0, float(eye_contact) - 40.0)
            emotion_score = max(0.0, float(emotion_score) - 30.0)

    return face_detected, eye_contact, head_position, emotion, emotion_score

def calculate_attention_score(eye_contact, activity_score, emotion_score):
    """Calculate attention score using weighted formula
    
    Attention Score = (0.4 × Eye Contact) + 
                     (0.3 × Interaction Activity) + 
                     (0.3 × Facial Emotion Detection)
    """
    score = (0.4 * float(eye_contact)) + (0.3 * float(activity_score)) + (0.3 * float(emotion_score))
    return min(100.0, max(0.0, float(score)))

def get_attention_level(score):
    """Categorize attention level based on score with fun names"""
    if score >= 85:
        return "🌟 Super Scholar"
    elif score >= 60:
        return "⚡ In the Zone"
    elif score >= 35:
        return "🌱 Warming Up"
    else:
        return "👻 Ghosting the Lesson"

def should_intervene(score):
    """Determine if intervention is needed"""
    return score < 40  # More forgiving

def get_intervention(attention_level):
    """Get positive intervention recommendation"""
    interventions = {
        "🌟 Super Scholar": {
            "intervention": "encourage",
            "message": "You're on fire! 🔥 Keep crushing it!"
        },
        "⚡ In the Zone": {
            "intervention": "refresh",
            "message": "Doing great! Grab a sip of water if you need it. 💧"
        },
        "🌱 Warming Up": {
            "intervention": "quiz",
            "message": "Fun fact time! Let's wake up that brain. 🧠✨"
        },
        "👻 Ghosting the Lesson": {
            "intervention": "motivation",
            "message": "Earth to student! 🚀 Let's warp back to the lesson!"
        }
    }
    return interventions.get(attention_level, interventions["🌱 Warming Up"])

@app.route('/analyze', methods=['POST'])
def analyze():
    """Analyze attention from video frame"""
    try:
        data = request.get_json()
        img = decode_image(data['image'])
        
        if img is None:
            return jsonify({'error': 'Invalid image'}), 400
        
        # Run detections using Face Mesh
        face_detected, eye_contact, head_position, emotion, emotion_score = analyze_face(img)
        
        # Calculate activity score
        mouse_active = data.get('mouse_active', False)
        keyboard_active = data.get('keyboard_active', False)
        activity_score = 100 if (mouse_active or keyboard_active) else 60
        
        # Calculate final attention score
        attention_score = calculate_attention_score(eye_contact, activity_score, emotion_score)
        attention_level = get_attention_level(attention_score)
        
        # Gamification: Update Streak
        global student_stats
        if attention_score >= 80:
            student_stats['streak'] += 1
            if student_stats['streak'] > student_stats['highest_streak']:
                student_stats['highest_streak'] = student_stats['streak']
        elif attention_score < 40:
            student_stats['streak'] = 0
        
        # Check if intervention needed
        should_intervene_flag = should_intervene(attention_score)
        intervention = get_intervention(attention_level) if should_intervene_flag else None
        
        # Store in history
        analysis_history.append({
            'score': attention_score,
            'level': attention_level,
            'emotion': emotion
        })
        
        response = {
            'attention_score': float(f"{attention_score:.1f}"),
            'attention_level': attention_level,
            'eye_contact': float(f"{eye_contact:.1f}"),
            'activity_score': float(f"{activity_score:.1f}"),
            'emotion': emotion,
            'emotion_score': float(f"{emotion_score:.1f}"),
            'face_detected': face_detected,
            'head_position': head_position,
            'should_intervene': should_intervene_flag,
            'intervention': intervention,
            'streak': student_stats['streak'],
            'highest_streak': student_stats['highest_streak']
        }
        
        return jsonify(response), 200
    
    except Exception as e:
        print(f"Error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/analyze-pdf', methods=['POST'])
def analyze_pdf():
    """Extract text from PDF and generate simplified learning results"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'No file part'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'error': 'No selected file'}), 400

        # Read PDF content
        reader = PyPDF2.PdfReader(io.BytesIO(file.read()))
        full_text = ""
        for page in reader.pages:
            full_text += page.extract_text() + "\n"
        
        if not full_text.strip():
            return jsonify({'success': False, 'error': 'Could not extract text from PDF'}), 400

        # Heuristic Analysis (Simplified)
        # 1. Summary (First ~400 chars)
        summary = full_text.strip()[:400] + "..." if len(full_text) > 400 else full_text
        
        # 2. Key Words
        # Simple extraction: words >= 5 chars, sorted by frequency
        words = re.findall(r'\b[A-Za-z]{5,}\b', full_text.lower())
        stop_words = {'the', 'about', 'above', 'after', 'again', 'against', 'these', 'those', 'their', 'there'}
        filtered_words = [w for w in words if w not in stop_words]
        from collections import Counter
        common_words = [w.capitalize() for w, count in Counter(filtered_words).most_common(7)]
        
        # 3. Simplified Text (AI persona simulation)
        # We'll use the existing simplified logic pattern
        simplified_text = f"Essentially, this document discusses {common_words[0]} and {common_words[1] if len(common_words)>1 else 'related topics'}. " \
                         f"It covers the core concepts of {', '.join(common_words[:3])} in a way that's easy to understand. " \
                         "Focus on these main points and you'll master the material!"

        return jsonify({
            'success': True,
            'analysis': {
                'summary': summary,
                'key_words': common_words,
                'simplified': simplified_text
            }
        })
    except Exception as e:
        print(f"PDF Analysis Error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/')
def landing():
    """Serve the selection landing page"""
    return render_template('landing.html')

@app.route('/dashboard')
def dashboard():
    """Serve the main dashboard"""
    return render_template('index.html')

@app.route('/chatbot')
def chatbot():
    """Serve the ADHD AI Chatbot"""
    return render_template('chatbot.html')

@app.route('/stats', methods=['GET'])
def get_stats():
    """Get session statistics"""
    if not analysis_history:
        return jsonify({
            'average': 0,
            'peak': 0,
            'records': 0
        }), 200
    
    scores = [float(d['score']) for d in analysis_history if 'score' in d]
    if not scores:
        return jsonify({'average': 0, 'peak': 0, 'records': 0}), 200
        
    return jsonify({
        'average': float(f"{(sum(scores) / len(scores)):.1f}"),
        'peak': float(f"{max(scores):.1f}"),
        'records': len(scores),
        'last_level': analysis_history[-1]['level']
    }), 200

@app.route('/health', methods=['GET'])
def health():
    """Health check"""
    return jsonify({'status': 'ok'}), 200

@app.route('/api/voice-input', methods=['POST'])
def voice_input():
    """Process voice input and generate 3D animation"""
    try:
        data = request.get_json()
        audio_data = data.get('audio')
        
        if not audio_data:
            return jsonify({'error': 'No audio data received'}), 400
        
        # Decode base64 audio
        audio_bytes = base64.b64decode(audio_data.split(',')[1])
        
        # Convert audio to text using speech recognition
        # Note: In a real environment, we'd save this to a temp file or use an in-memory buffer
        # This is a simplified version for demonstration
        import io
        import wave
        
        audio_buffer = io.BytesIO(audio_bytes)
        with sr.AudioFile(audio_buffer) as source:
            audio = recognizer.record(source)
            text = recognizer.recognize_google(audio)
        
        # Generate 3D animation based on voice input
        animation_code = generate_animation(text)
        
        return jsonify({
            'success': True,
            'text': text,
            'animation': animation_code
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/text-input', methods=['POST'])
def text_input():
    """Process text input and generate 3D animation"""
    try:
        data = request.get_json()
        text = data.get('text', '')
        
        if not text:
            return jsonify({'error': 'No text provided'}), 400
        
        animation_code = generate_animation(text)
        
        return jsonify({
            'success': True,
            'text': text,
            'animation': animation_code
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# OpenAI Configuration (Add your key here!)
OPENAI_API_KEY = "your_api_key_here"
client = None
if HAS_OPENAI and OPENAI_API_KEY != "your_api_key_here":
    try:
        client = OpenAI(api_key=OPENAI_API_KEY)
    except Exception as e:
        print(f"OpenAI Client Init Error: {e}")

@app.route('/api/chat', methods=['POST'])
def chat():
    """AI Chatbot backend with Study Bot persona (ChatGPT Powered)"""
    try:
        data = request.get_json()
        user_input = data.get('message', '').strip()
        profile = data.get('profile', 'adhd') # Default to adhd
        
        if not user_input:
            return jsonify({'error': 'No message provided'}), 400

        response_text = ""
        emoji_summary = ""
        is_fallback = False

        # Attempt to use OpenAI if key is set
        if client:
            try:
                persona = "ADHD Study Bot" if profile == 'adhd' else "Dyslexia Reading Assistant"
                style_guide = "Focus on short, simple sentences and encouraging tone."
                if profile == 'dyslexia':
                    style_guide += " Use very simple words, avoid long paragraphs, and use clear spacing instructions."

                system_prompt = f"""You are a helpful {persona}. 
                Your goal is to simplify everything.
                {style_guide}
                Always provide:
                1. A 'Simplified Explanation' (2-3 short, easy sentences).
                2. An 'Emoji Summary' (A few words and emojis).
                Keep the tone extremely friendly and supportive."""
                
                completion = client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_input}
                    ],
                    max_tokens=150
                )
                raw_reply = completion.choices[0].message.content
                
                # Simple parsing to separate explanation and summary if GPT follows format
                # If it doesn't, we'll just wrap it.
                response_text = raw_reply.split('Emoji Summary')[0].replace('Simplified Explanation:', '').strip()
                if 'Emoji Summary' in raw_reply:
                    emoji_summary = raw_reply.split('Emoji Summary')[-1].replace(':', '').strip()
                else:
                    emoji_summary = "🤖 + 🧠 → ✨ Simplified by AI!"
            except Exception as e:
                print(f"GPT Error: {e}")
                is_fallback = True
        else:
            is_fallback = True

        if is_fallback:
            # Smart Fallback logic: Try keyword match first
            study_keywords = {
                'adhd': "ADHD is like having a Ferrari engine for a brain but with bicycle brakes! It makes you super creative but hard to sit still.",
                'dyslexia': "Dyslexia means your brain looks at words like a puzzle! You are often super creative and great at seeing the 'big picture'.",
                'focus': "Focus is a muscle! Try the '10-minute sprint'—work for 10 minutes, then wiggle for 2. It resets your brain battery.",
                'learn': "Learning is best when it's fun! Break your study into 'micro-tasks'. One page at a time, one win at a time.",
                'exam': "Exams are just puzzles. Treat them like a game where you collect points for every right answer. You've got this!",
                'memory': "Memory loves stories! To remember something, turn it into a silly song or a 3D movie in your head."
            }
            
            match = None
            for key, val in study_keywords.items():
                if key in user_input.lower():
                    match = val
                    break
            
            if match:
                response_text = match
                emoji_summary = "🧠 + 📖 → 🏆 Learning Power! \nKeep it simple, keep it movin'!"
            else:
                # Generic "Simplifier" for unknown inputs
                # Extract first 1-2 bits of their sentence and simplify it
                parts = re.split(r'[,.!?]', user_input)
                simple_base = parts[0].strip() if parts else user_input
                
                response_text = f"I'm listening! You're talking about: '{simple_base}'. To make it simple: Focus on the most important part first. Take one small step, and you'll reach your goal! You're doing great. ✨"
                emoji_summary = "📝 + ✂️ → 🔹 Simplified! \nSmall steps = Big wins ⚡"

        # Format exactly as requested
        final_html = f"""
            <b>🔹 Simplified Explanation:</b>
            <div class="result-card green">
              {response_text}
            </div>
            <div style="height:10px"></div>
            <b>🔹 Emoji Summary:</b>
            <div class="result-card blue">
              {emoji_summary}
            </div>
        """

        return jsonify({
            'success': True,
            'reply': final_html,
            'powered_by': 'ChatGPT' if not is_fallback else 'Local AI'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("=" * 60)
    print("NeuroAdapt AI - Smart Attention Detection System")
    print("=" * 60)
    print("Backend running on: http://localhost:5001")
    print("=" * 60)
    app.run(debug=True, host='0.0.0.0', port=5001)