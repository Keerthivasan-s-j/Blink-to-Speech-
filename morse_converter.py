# Enhanced Morse Code Converter
from morse_log import log

def convertMorseToText(s):
    """Convert morse code string to text character"""
    if not s or len(s) < 2:
        # Don't convert incomplete morse codes
        return None
    
    morseDict = {
        '.-': 'a',
        '-...': 'b',
        '-.-.': 'c',
        '-..': 'd',
        '.': 'e',
        '..-.': 'f',
        '--.': 'g',
        '....': 'h',
        '..': 'i',
        '.---': 'j',
        '-.-': 'k',
        '.-..': 'l',
        '--': 'm',
        '-.': 'n',
        '---': 'o',
        '.--.': 'p',
        '--.-': 'q',
        '.-.': 'r',
        '...': 's',
        '-': 't',
        '..-': 'u',
        '...-': 'v',
        '.--': 'w',
        '-..-': 'x',
        '-.--': 'y',
        '--..': 'z',
        '-----': '0',
        '.----': '1',
        '..---': '2',
        '...--': '3',
        '....-': '4',
        '.....': '5',
        '-....': '6',
        '--...': '7',
        '---..': '8',
        '----.': '9',
        '.-.-.-': '.',
        '--..--': ',',
        '..--..': '?',
        '-.-.--': '!',
        '-....-': '-',
        '-.--.': '(',
        '-.--.-': ')',
        '---...': ':',
    }

    result = morseDict.get(s, None)
    if result:
        log(f"Morse '{s}' converted to '{result}'")
    return result

def get_blink_character(blink_type):
    """
    Convert blink type to character
    blink_type: 'dot', 'dash', 'space', 'delete'
    """
    if blink_type == 'dot':
        return '.'
    elif blink_type == 'dash':
        return '-'
    elif blink_type == 'space':
        return ' '
    elif blink_type == 'delete':
        return 'DELETE'
    return None

def process_blink_sequence(blink_sequence):
    """Process a sequence of blinks to convert to characters"""
    if not blink_sequence:
        return ""
    
    text = ""
    for blink in blink_sequence:
        char = get_blink_character(blink)
        if char == 'DELETE':
            if text:
                text = text[:-1]
        else:
            text += char
    
    return text

def convert_dot_dash_to_character(dot_dash_string):
    """Convert dot-dash string to character"""
    if not dot_dash_string:
        return ""
    
    result = convertMorseToText(dot_dash_string)
    return result if result else ""

def is_valid_morse(s):
    """Check if string is valid morse code"""
    if not s:
        return False
    return all(c in '.,-' for c in s)

def split_morse_words(morse_string):
    """Split morse string by spaces to get words"""
    if not morse_string:
        return []
    return morse_string.split(' ')

def morse_to_words(morse_string):
    """Convert full morse string to words"""
    if not morse_string:
        return []
    
    words = []
    # Split by double space for words
    word_parts = morse_string.split('   ')
    
    for word_part in word_parts:
        # Split by single space for characters
        char_morse_list = word_part.split(' ')
        word = ""
        for char_morse in char_morse_list:
            char = convertMorseToText(char_morse.strip())
            if char:
                word += char
        if word:
            words.append(word)
    
    return words



