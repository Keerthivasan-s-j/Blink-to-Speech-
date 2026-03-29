from flask import Flask, render_template, Response, jsonify, send_file, send_from_directory, request
from morse_camera import Camera
from morse_eyes import Detectmorse
from morse_tts import tts
from morse_nlp_simple import nlp_engine
from morse_clipboard import clipboard
from morse_analytics import analytics
import time
from morse_log import log
import json
import traceback
import io
from datetime import datetime

app = Flask(__name__)
morse = None
camera = None

def init_app():
    """Initialize camera and detection"""
    global morse, camera
    try:
        camera = Camera()
        morse = Detectmorse()
        if camera.is_available():
            print("✓ Camera initialized successfully")
        else:
            print("⚠ Camera not available - using test mode")
        return True
    except Exception as e:
        print(f"✗ Error initializing app: {str(e)}")
        log(f"App initialization error: {str(e)}")
        return False

# Initialize on startup
if not init_app():
    print("Warning: App initialized in fallback mode")

@app.route('/')
def index():
    """Video streaming home page."""
    return render_template('index_enhanced.html')


def gen(camera):
    """Video frame generator"""
    frame_count = 0
    error_count = 0
    max_errors = 50
    import time
    last_time = time.time()
    fps_log_interval = 30
    
    while True:
        try:
            frame = camera.get_frame()
            jpeg, L = morse.calculate(frame)  # Now returns JPEG instead of PNG
            frame_count += 1
            error_count = 0  # Reset error counter on success
            
            # Log FPS periodically
            if frame_count % fps_log_interval == 0:
                current_time = time.time()
                elapsed = current_time - last_time
                current_fps = fps_log_interval / elapsed if elapsed > 0 else 0
                print(f"✓ Video FPS: {current_fps:.1f} | Frames: {frame_count}")
                last_time = current_time
            
            # JPEG encoding is much faster than PNG for streaming video
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n')
        except Exception as e:
            error_count += 1
            if error_count % 10 == 0:
                print(f"⚠ Video streaming error (#{error_count}): {str(e)}")
                log(f"Video streaming error: {str(e)}")
            
            if error_count > max_errors:
                print("✗ Too many video streaming errors - stopping stream")
                log("Video stream stopped due to excessive errors")
                break
            
            time.sleep(0.1)
            continue


@app.route('/video_feed')
def video_feed():
    """Video streaming route"""
    if camera is None:
        return "Camera not initialized", 500
    return Response(gen(camera),
                    mimetype='multipart/x-mixed-replace; boundary=frame')


@app.route('/data_stream')
def data_stream():
    """Server-sent events for real-time data updates"""
    def events():
        try:
            last_state = None
            while True:
                if morse is None:
                    yield f"data: {json.dumps({'error': 'Detection system not initialized'})}\n\n"
                else:
                    state = morse.get_current_state()
                    # Add live morse preview translation
                    morse_preview = ""
                    if state.get('current_morse'):
                        from morse_converter import convertMorseToText
                        preview = convertMorseToText(state['current_morse'])
                        morse_preview = preview if preview else ""
                    
                    data = {
                        'typed_text': state['typed_text'],
                        'morse': state['current_morse'],
                        'morse_preview': morse_preview,  # Live translation preview
                        'suggestions': state['suggestions'],
                        'suggestion_count': len(state.get('suggestions', [])),
                        'final': morse.final,
                        'sos_active': morse.sos_active,
                        'sos_status': state['sos_status'],
                        'is_receiving_blinks': len(state.get('current_morse', '')) > 0
                    }
                    
                    # Only send if state changed (optimization)
                    if data != last_state:
                        yield f"data: {json.dumps(data)}\n\n"
                        last_state = data
                    
                time.sleep(0.05)  # 20fps update rate
        except GeneratorExit:
            log("SSE stream closed")
            pass
        except Exception as e:
            log(f"Data stream error: {str(e)}")
    
    return Response(events(), content_type='text/event-stream')


@app.route('/get_state')
def get_state():
    """Get current application state"""
    try:
        if morse is None:
            return jsonify({'error': 'Detection system not initialized'}), 500
        
        state = morse.get_current_state()
        return jsonify({
            'typed_text': state['typed_text'],
            'morse': state['current_morse'],
            'suggestions': state['suggestions'],
            'final': morse.final,
            'sos_active': morse.sos_active,
            'sos_status': state['sos_status']
        })
    except Exception as e:
        log(f"Error getting state: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/clear_text', methods=['POST'])
def clear_text():
    """Clear all typed text"""
    try:
        if morse is None:
            return jsonify({'status': 'error', 'message': 'Detection system not initialized'}), 500
        
        morse.clear_text()
        return jsonify({'status': 'success'})
    except Exception as e:
        log(f"Error clearing text: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/select_suggestion/<int:index>', methods=['POST'])
def select_suggestion(index):
    """Select a word suggestion - DEPRECATED: use select_suggestion_by_text instead"""
    try:
        if morse is None:
            return jsonify({'status': 'error', 'message': 'Detection system not initialized'}), 500
        
        suggestions = morse.current_suggestions
        if 0 <= index < len(suggestions):
            selected = suggestions[index]
            morse.typed_text += selected + " "
            morse.L = []
            morse.update_suggestions()
            return jsonify({'status': 'success', 'selected': selected})
        return jsonify({'status': 'error', 'message': 'Invalid suggestion index'}), 400
    except Exception as e:
        log(f"Error selecting suggestion: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/select_suggestion_by_text', methods=['POST'])
def select_suggestion_by_text():
    """Select a word suggestion by the actual text (more reliable than index)"""
    try:
        if morse is None:
            return jsonify({'status': 'error', 'message': 'Detection system not initialized'}), 500
        
        # Get the suggestion text from the request
        suggestion_text = request.form.get('suggestion', '').strip()
        
        if not suggestion_text:
            log("Error: Empty suggestion text received")
            return jsonify({'status': 'error', 'message': 'No suggestion provided'}), 400
        
        # Validate that suggestion is in the current list
        if suggestion_text not in morse.current_suggestions:
            log(f"Warning: Suggestion '{suggestion_text}' not in current list: {morse.current_suggestions}")
            # Still add it anyway as fallback
        
        # Add the selected suggestion to typed text
        morse.typed_text += suggestion_text + " "
        morse.L = []  # Clear pending morse
        morse.hovered_suggestion = -1  # Clear hover state
        morse.update_suggestions()  # Update for next word
        
        log(f"✓ Selected suggestion: '{suggestion_text}' → typed_text now: '{morse.typed_text}'")
        
        return jsonify({
            'status': 'success', 
            'selected': suggestion_text,
            'typed_text': morse.typed_text,
            'new_suggestions': morse.current_suggestions
        })
    except Exception as e:
        log(f"✗ Error selecting suggestion by text: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/set_hovered_suggestion/<int:index>', methods=['POST'])
def set_hovered_suggestion(index):
    """Set which suggestion the cursor is hovering over (for blink-to-select)"""
    try:
        if morse is None:
            return jsonify({'status': 'ok'}), 200
        
        # Update which suggestion is currently hovered by the cursor
        if 0 <= index < len(morse.current_suggestions):
            morse.hovered_suggestion = index
        else:
            morse.hovered_suggestion = -1
        
        return jsonify({'status': 'ok'}), 200
    except Exception as e:
        return jsonify({'status': 'ok'}), 200  # Fail silently


# ===== NEW FEATURE ROUTES =====

@app.route('/delete_char', methods=['POST'])
def delete_char():
    """Delete last character from morse or text"""
    try:
        if morse is None:
            return jsonify({'status': 'error', 'message': 'Detection system not initialized'}), 500
        
        # If morse code is pending, delete from morse; otherwise delete from typed text
        if morse.L:
            morse.L.pop()
        elif morse.typed_text:
            morse.typed_text = morse.typed_text[:-1]
        
        morse.update_suggestions()
        
        # Log to analytics
        analytics.log_text_event('delete_char', morse.typed_text)
        
        return jsonify({'status': 'success', 'text': morse.typed_text, 'morse': ''.join(morse.L)})
    except Exception as e:
        log(f"Error deleting character: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/add_space', methods=['POST'])
def add_space():
    """Add space character"""
    try:
        if morse is None:
            return jsonify({'status': 'error', 'message': 'Detection system not initialized'}), 500
        
        # Convert any pending morse first
        if morse.L:
            # Get the morse converter
            from morse_converter import convertMorseToText
            morse_code = ''.join(morse.L)
            converted = convertMorseToText(morse_code)
            morse.typed_text += converted
            morse.L = []
        
        # Add space
        morse.typed_text += " "
        morse.characters_typed += 1
        analytics.log_character(' ')
        morse.update_suggestions()
        
        analytics.log_text_event('add_space', morse.typed_text)
        
        return jsonify({'status': 'success', 'text': morse.typed_text})
    except Exception as e:
        log(f"Error adding space: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/convert_morse', methods=['POST'])
def convert_morse():
    """Convert current morse to text"""
    try:
        if morse is None:
            return jsonify({'status': 'error', 'message': 'Detection system not initialized'}), 500
        
        if not morse.L:
            return jsonify({'status': 'success', 'text': morse.typed_text, 'converted': ''})
        
        from morse_converter import convertMorseToText
        morse_code = ''.join(morse.L)
        converted = convertMorseToText(morse_code)
        morse.typed_text += converted
        morse.L = []
        morse.characters_typed += len(converted)
        
        # Log characters
        for char in converted:
            analytics.log_character(char)
        
        morse.update_suggestions()
        analytics.log_text_event('convert_morse', morse.typed_text)
        
        return jsonify({'status': 'success', 'text': morse.typed_text, 'converted': converted})
    except Exception as e:
        log(f"Error converting morse: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/speak_text', methods=['POST'])
def speak_text():
    """Use text-to-speech to speak the generated text"""
    try:
        data = request.get_json() or {}
        text = data.get('text', morse.typed_text if morse else '')
        
        if not text:
            return jsonify({'status': 'error', 'message': 'No text to speak'}), 400
        
        if not tts.is_available():
            return jsonify({'status': 'error', 'message': 'TTS not available'}), 500
        
        # Set TTS properties if provided
        if 'rate' in data:
            tts.set_rate(data['rate'])
        if 'voice' in data:
            tts.engine.set_voice(data['voice'])
        
        # Speak asynchronously
        tts.speak(text)
        
        analytics.log_text_event('speak_text', text)
        
        return jsonify({'status': 'success', 'message': 'Speaking...', 'is_speaking': tts.engine.is_speaking})
    except Exception as e:
        log(f"Error in TTS: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/complete_sentence', methods=['POST'])
def complete_sentence():
    """Get sentence completion suggestions"""
    try:
        data = request.get_json() or {}
        text = data.get('text', morse.typed_text if morse else '')
        
        if not text:
            return jsonify({'status': 'success', 'completions': []})
        
        # Get sentence suggestions from simple NLP engine
        suggestions = nlp_engine.get_sentence_suggestions(text, max_suggestions=3)
        completions = [{'completion': s, 'confidence': 95, 'type': 'phrase'} for s in suggestions]
        
        return jsonify({
            'status': 'success',
            'original': text,
            'completions': completions
        })
    except Exception as e:
        log(f"Error in sentence completion: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e), 'completions': []}), 500


@app.route('/auto_correct', methods=['POST'])
def auto_correct():
    """Apply error correction to text"""
    try:
        data = request.get_json() or {}
        text = data.get('text', morse.typed_text if morse else '')
        
        if not text:
            return jsonify({'status': 'error', 'message': 'No text to correct'}), 400
        
        # Use simple NLP error correction
        corrected = nlp_engine.correct_text(text)
        
        return jsonify({
            'status': 'success',
            'original': text,
            'corrected': corrected,
            'changes': []
        })
    except Exception as e:
        log(f"Error in auto-correct: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/copy_text', methods=['POST'])
def copy_text():
    """Copy text to clipboard"""
    try:
        data = request.get_json() or {}
        text = data.get('text', morse.typed_text if morse else '')
        
        if not text:
            return jsonify({'status': 'error', 'message': 'No text to copy'}), 400
        
        result = clipboard.copy_to_clipboard(text)
        
        if result['success']:
            analytics.log_text_event('copy_text', text)
            return jsonify({'status': 'success', 'message': result['message']})
        else:
            return jsonify({'status': 'error', 'message': result['message']}), 500
    except Exception as e:
        log(f"Error copying text: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/download_text', methods=['POST'])
def download_text():
    """Download text as .txt file"""
    try:
        data = request.get_json() or {}
        text = data.get('text', morse.typed_text if morse else '')
        
        if not text:
            return jsonify({'status': 'error', 'message': 'No text to download'}), 400
        
        result = clipboard.export_text(text)
        
        if result['success']:
            # Serve the file
            filename = result['path'].split('\\')[-1] if '\\' in result['path'] else result['path'].split('/')[-1]
            analytics.log_text_event('download_text', text)
            
            return send_file(
                io.BytesIO(text.encode('utf-8')),
                mimetype='text/plain',
                as_attachment=True,
                download_name=filename
            )
        else:
            return jsonify({'status': 'error', 'message': result['message']}), 500
    except Exception as e:
        log(f"Error downloading text: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/analytics', methods=['GET'])
def get_analytics():
    """Get analytics and dashboard data"""
    try:
        dashboard_data = analytics.get_dashboard_data()
        return jsonify({
            'status': 'success',
            'data': dashboard_data,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        log(f"Error getting analytics: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/update_tts_rate/<float:rate>', methods=['POST'])
def update_tts_rate(rate):
    """Update TTS speech rate"""
    try:
        if tts.is_available():
            tts.set_rate(rate)
            analytics.log_text_event('tts_rate_changed', f'rate={rate}')
            return jsonify({'status': 'success', 'rate': rate})
        else:
            return jsonify({'status': 'error', 'message': 'TTS not available'}), 500
    except Exception as e:
        log(f"Error updating TTS rate: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/update_tts_voice/<int:voice_index>', methods=['POST'])
def update_tts_voice(voice_index):
    """Update TTS voice"""
    try:
        if tts.is_available():
            tts.engine.set_voice(voice_index)
            analytics.log_text_event('tts_voice_changed', f'voice_index={voice_index}')
            return jsonify({'status': 'success', 'voice_index': voice_index})
        else:
            return jsonify({'status': 'error', 'message': 'TTS not available'}), 500
    except Exception as e:
        log(f"Error updating TTS voice: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/tts_voices', methods=['GET'])
def get_tts_voices():
    """Get available TTS voices"""
    try:
        voices = tts.engine.get_voices()
        return jsonify({
            'status': 'success',
            'voices': voices,
            'available': tts.is_available()
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e), 'voices': []}), 500


@app.route('/get_suggestions', methods=['POST', 'GET'])
def get_suggestions():
    """Get Google Keyboard-style suggestions (words + sentences) - Smart Text Editor endpoint"""
    try:
        # Support both GET and POST
        if request.method == 'GET':
            text = request.args.get('text', '')
        else:
            data = request.get_json() or {}
            text = data.get('text', morse.typed_text if morse else '')
        
        max_words = request.args.get('max_words', 4, type=int) if request.method == 'GET' else 4
        max_sentences = request.args.get('max_sentences', 3, type=int) if request.method == 'GET' else 3
        
        if not text:
            return jsonify({
                'status': 'success',
                'suggestions': [],
                'words': [],
                'sentences': [],
                'corrected': text
            })
        
        # Import suggestion engine if available
        try:
            from morse_suggestions import SuggestionEngine
            suggest_engine = SuggestionEngine()
            
            # Get word suggestions from last word
            words = text.split()
            if words:
                last_word = words[-1].lower()
                suggestions = suggest_engine.get_suggestions(last_word)[:max_words]
            else:
                suggestions = []
            
            # For smart editor, return flat list of suggestions
            return jsonify({
                'status': 'success',
                'suggestions': suggestions,
                'words': suggestions,  # Also provide words for backward compatibility
                'sentences': [],
                'text': text
            })
        except ImportError:
            # Fallback to simple NLP engine
            all_suggestions = nlp_engine.get_all_suggestions(text, max_words, max_sentences)
            
            return jsonify({
                'status': 'success',
                'words': all_suggestions['words'],
                'sentences': all_suggestions['sentences'],
                'suggestions': all_suggestions['words'],  # For smart editor compatibility
                'corrected': all_suggestions['corrected'],
                'text': text
            })
    except Exception as e:
        log(f"Error getting suggestions: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e),
            'suggestions': [],
            'words': [],
            'sentences': []
        }), 500


@app.route('/help')
def help_page():
    """Help and status page"""
    try:
        status = {
            'app_running': True,
            'camera_available': camera.is_available() if camera else False,
            'detection_ready': morse is not None,
            'version': '2.0 Enhanced'
        }
        return jsonify(status)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ===== EMERGENCY SOS ROUTES =====

@app.route('/sos/activate', methods=['POST'])
def activate_sos():
    """Manually activate SOS emergency alarm"""
    try:
        if morse is None:
            return jsonify({'status': 'error', 'message': 'Detection system not initialized'}), 500
        
        data = request.get_json() or {}
        continuous = data.get('continuous', True)
        
        success = morse.activate_sos_emergency(continuous=continuous)
        
        if success:
            status = morse.get_sos_status()
            log(f"🚨 SOS activated via endpoint - Continuous: {continuous}")
            return jsonify({
                'status': 'success',
                'message': 'SOS alarm activated',
                'sos_status': status
            })
        else:
            return jsonify({
                'status': 'error',
                'message': 'SOS already active'
            }), 400
    except Exception as e:
        log(f"Error activating SOS: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/sos/deactivate', methods=['POST'])
def deactivate_sos():
    """Manually deactivate SOS emergency alarm"""
    try:
        if morse is None:
            return jsonify({'status': 'error', 'message': 'Detection system not initialized'}), 500
        
        success = morse.deactivate_sos_emergency()
        
        if success:
            status = morse.get_sos_status()
            log("🔇 SOS deactivated via endpoint")
            return jsonify({
                'status': 'success',
                'message': 'SOS alarm deactivated',
                'sos_status': status
            })
        else:
            return jsonify({
                'status': 'error',
                'message': 'SOS not currently active'
            }), 400
    except Exception as e:
        log(f"Error deactivating SOS: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/sos/status', methods=['GET'])
def get_sos_status():
    """Get current SOS status"""
    try:
        if morse is None:
            return jsonify({'status': 'error', 'message': 'Detection system not initialized'}), 500
        
        sos_status = morse.get_sos_status()
        alert_status = morse.alert_system.get_sos_status()
        
        return jsonify({
            'status': 'success',
            'sos_status': sos_status,
            'alert_status': alert_status
        })
    except Exception as e:
        log(f"Error getting SOS status: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/sos/set_trigger_mode/<mode>', methods=['POST'])
def set_sos_trigger_mode(mode):
    """Set SOS trigger detection mode"""
    try:
        if morse is None:
            return jsonify({'status': 'error', 'message': 'Detection system not initialized'}), 500
        
        valid_modes = ['triple_blink', 'upward_gaze', 'extreme_motion']
        if mode not in valid_modes:
            return jsonify({
                'status': 'error',
                'message': f'Invalid mode. Valid modes: {valid_modes}'
            }), 400
        
        success = morse.set_sos_trigger_mode(mode)
        
        if success:
            return jsonify({
                'status': 'success',
                'message': f'SOS trigger mode set to: {mode}',
                'mode': mode
            })
        else:
            return jsonify({
                'status': 'error',
                'message': 'Failed to set SOS trigger mode'
            }), 400
    except Exception as e:
        log(f"Error setting SOS trigger mode: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/sos/set_alarm_pattern/<pattern>', methods=['POST'])
def set_sos_alarm_pattern(pattern):
    """Set alarm sound pattern (sos, emergency, warning)"""
    try:
        if morse is None or not hasattr(morse, 'alert_system'):
            return jsonify({'status': 'error', 'message': 'Detection system not initialized'}), 500
        
        valid_patterns = ['sos', 'emergency', 'warning']
        if pattern not in valid_patterns:
            return jsonify({
                'status': 'error',
                'message': f'Invalid pattern. Valid patterns: {valid_patterns}'
            }), 400
        
        success = morse.alert_system.set_alarm_pattern(pattern)
        
        if success:
            return jsonify({
                'status': 'success',
                'message': f'Alarm pattern set to: {pattern}',
                'pattern': pattern
            })
        else:
            return jsonify({
                'status': 'error',
                'message': 'Failed to set alarm pattern'
            }), 400
    except Exception as e:
        log(f"Error setting alarm pattern: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


# ===== SMART TEXT EDITOR ENDPOINTS =====

@app.route('/detect_corrections', methods=['GET'])
def detect_corrections():
    """Detect spelling mistakes and return correction suggestions"""
    try:
        text = request.args.get('text', '')
        
        if not text or len(text) < 2:
            return jsonify({
                'status': 'success',
                'corrections': []
            })
        
        # Use simple NLP engine's spell checking capability
        corrections = []
        
        try:
            from morse_nlp_simple import SimpleNLP, COMMON_WORDS
            nlp = SimpleNLP()
            
            # Split into words and check each
            words = text.split()
            for word in words:
                # Remove punctuation for checking
                clean_word = word.strip('.,!?;:\'"')
                
                # Check if word is in common words (if not, it might be misspelled)
                if clean_word.lower() not in COMMON_WORDS and len(clean_word) > 2:
                    # Try to find corrections using TextBlob
                    try:
                        from textblob import TextBlob
                        blob = TextBlob(clean_word)
                        corrected = str(blob.correct())
                        
                        if corrected != clean_word.lower():
                            corrections.append({
                                'original': clean_word,
                                'corrected': corrected,
                                'confidence': 85
                            })
                    except:
                        # TextBlob not available, skip
                        pass
        except ImportError:
            # Fallback: use simple NLP for text correction
            corrected_text = nlp_engine.correct_text(text)
            
            # Extract differences (simple approach: word by word)
            original_words = text.split()
            corrected_words = corrected_text.split()
            
            for orig, corr in zip(original_words, corrected_words):
                if orig != corr:
                    corrections.append({
                        'original': orig,
                        'corrected': corr,
                        'confidence': 80
                    })
        
        return jsonify({
            'status': 'success',
            'corrections': corrections,
            'text': text
        })
    except Exception as e:
        log(f"Error detecting corrections: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e),
            'corrections': []
        }), 500


@app.route('/suggest_corrections', methods=['GET'])
def suggest_corrections():
    """Get correction suggestions for a specific word"""
    try:
        word = request.args.get('word', '')
        
        if not word or len(word) < 2:
            return jsonify({
                'status': 'success',
                'suggestions': []
            })
        
        suggestions = []
        
        try:
            from textblob import TextBlob
            # TextBlob provides spelling corrections
            blob = TextBlob(word)
            corrected = str(blob.correct())
            
            if corrected != word.lower():
                suggestions.append({
                    'suggestion': corrected,
                    'confidence': 90
                })
        except:
            # TextBlob not available, try simple approach
            try:
                from difflib import SequenceMatcher
                from morse_nlp_simple import SimpleNLP, COMMON_WORDS
                nlp = SimpleNLP()
                
                # Find similar words in common words
                for common_word in COMMON_WORDS[:100]:  # Check first 100 common words
                    ratio = SequenceMatcher(None, word.lower(), common_word).ratio()
                    if 0.7 < ratio < 1.0:  # 70-99% similar
                        suggestions.append({
                            'suggestion': common_word,
                            'confidence': int(ratio * 100)
                        })
                
                # Sort by confidence
                suggestions = sorted(suggestions, key=lambda x: x['confidence'], reverse=True)[:3]
            except:
                pass
        
        return jsonify({
            'status': 'success',
            'suggestions': suggestions,
            'word': word
        })
    except Exception as e:
        log(f"Error suggesting corrections: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e),
            'suggestions': []
        }), 500


# ===== GAZE CONTROL ENDPOINTS =====

@app.route('/toggle_gaze_control', methods=['POST'])
def toggle_gaze_control():
    """Toggle cursor movement via eye gaze on/off"""
    try:
        if morse is None:
            return jsonify({'status': 'error', 'message': 'Detection system not initialized'}), 500
        
        # Toggle the state
        morse.gaze_cursor_control_enabled = not morse.gaze_cursor_control_enabled
        
        status = 'enabled' if morse.gaze_cursor_control_enabled else 'disabled'
        
        log(f"Gaze cursor control {status}")
        
        return jsonify({
            'status': 'success',
            'message': f'Gaze cursor control {status}',
            'gaze_control_enabled': morse.gaze_cursor_control_enabled
        })
    except Exception as e:
        log(f"Error toggling gaze control: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/get_gaze_control_status', methods=['GET'])
def get_gaze_control_status():
    """Get current gaze cursor control status"""
    try:
        if morse is None:
            return jsonify({'status': 'error', 'message': 'Detection system not initialized'}), 500
        
        return jsonify({
            'status': 'success',
            'gaze_control_enabled': morse.gaze_cursor_control_enabled
        })
    except Exception as e:
        log(f"Error getting gaze control status: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({'error': 'Page not found'}), 404


@app.errorhandler(500)
def server_error(error):
    """Handle 500 errors"""
    log(f"Server error: {str(error)}")
    return jsonify({'error': 'Internal server error'}), 500


if __name__ == '__main__':
    try:
        print("\n" + "="*50)
        print("Blink-To-Speak Enhanced - Starting Server")
        print("="*50)
        print(f"Camera Status: {'✓ Ready' if camera and camera.is_available() else '⚠ Test Mode'}")
        print(f"Detection Status: {'✓ Ready' if morse else '✗ Not Ready'}")
        print(f"Web Interface: http://localhost:5000")
        print("="*50 + "\n")
        
        app.run(host='0.0.0.0', debug=False, threaded=True, use_reloader=False)
    except KeyboardInterrupt:
        print("\n✓ Server shutdown by user")
    except Exception as e:
        print(f"\n✗ Server error: {str(e)}")
        log(f"Flask app error: {traceback.format_exc()}")
    finally:
        print("Cleaning up...")
        try:
            if camera:
                del camera
            if morse:
                del morse
        except:
            pass
        log("Flask app shutdown")
