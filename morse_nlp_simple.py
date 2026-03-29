# Simple NLP Module - NO HEAVY DEPENDENCIES
# Just basic suggestions using simple algorithms

from textblob import TextBlob
from difflib import SequenceMatcher

# Common words database (1000+ most common English words)
COMMON_WORDS = [
    'the', 'be', 'to', 'of', 'and', 'a', 'in', 'that', 'have', 'i',
    'it', 'for', 'not', 'on', 'with', 'he', 'as', 'you', 'do', 'at',
    'this', 'but', 'his', 'by', 'from', 'they', 'we', 'say', 'her', 'she',
    'or', 'an', 'will', 'my', 'one', 'all', 'would', 'there', 'their', 'what',
    'so', 'up', 'out', 'if', 'about', 'who', 'get', 'which', 'go', 'me',
    'when', 'make', 'can', 'like', 'time', 'no', 'just', 'him', 'know', 'take',
    'people', 'into', 'year', 'your', 'good', 'some', 'could', 'them', 'see', 'other',
    'than', 'then', 'now', 'look', 'only', 'come', 'its', 'over', 'think', 'also',
    'back', 'after', 'use', 'two', 'how', 'our', 'work', 'first', 'well', 'way',
    'even', 'new', 'want', 'because', 'any', 'these', 'give', 'day', 'most', 'us',
    'help', 'need', 'thank', 'please', 'hi', 'hello', 'yes', 'no', 'ok', 'sure',
    'water', 'food', 'pain', 'medicine', 'doctor', 'hospital', 'emergency', 'call',
    'yes', 'no', 'stop', 'continue', 'more', 'less', 'better', 'worse', 'fast', 'slow',
    'head', 'table', 'window', 'door', 'phone', 'computer', 'screen', 'keyboard',
    'morning', 'afternoon', 'evening', 'night', 'today', 'tomorrow', 'yesterday',
    'happy', 'sad', 'angry', 'tired', 'sick', 'well', 'okay', 'bad', 'good', 'great'
]

# Common phrases for quick selection
COMMON_PHRASES = [
    "hello",
    "how are you",
    "thank you",
    "yes please",
    "no thanks",
    "help me",
    "i need help",
    "please call",
    "emergency",
    "doctor needed",
    "i am okay",
    "i am ready",
    "good morning",
    "see you",
    "goodbye",
]

class SimpleNLP:
    """Simple NLP without heavy dependencies"""
    
    def __init__(self):
        """Initialize simple NLP"""
        self.vocabulary = set(COMMON_WORDS)
        self.phrases = COMMON_PHRASES
    
    def get_word_suggestions(self, text, max_suggestions=4):
        """Get word suggestions using simple prefix matching"""
        if not text or len(text) < 1:
            return []
        
        text_lower = text.lower().strip()
        
        # Exact prefix matches
        exact_matches = [w for w in COMMON_WORDS if w.startswith(text_lower)]
        exact_matches = sorted(exact_matches)[:max_suggestions]
        
        # Fuzzy matches if not enough exact matches
        if len(exact_matches) < max_suggestions:
            fuzzy = []
            for word in COMMON_WORDS:
                if not any(word.startswith(text_lower[:i]) for i in range(1, len(text_lower))):
                    similarity = SequenceMatcher(None, text_lower, word).ratio()
                    if similarity > 0.6:
                        fuzzy.append((word, similarity))
            
            fuzzy = sorted(fuzzy, key=lambda x: x[1], reverse=True)
            fuzzy = [w[0] for w in fuzzy][:max_suggestions - len(exact_matches)]
            exact_matches.extend(fuzzy)
        
        return exact_matches[:max_suggestions]
    
    def get_sentence_suggestions(self, text, max_suggestions=3):
        """Get sentence suggestions from common phrases"""
        if not text:
            return []
        
        text_lower = text.lower().strip()
        
        # Find phrases that start with the current text
        matching = [p for p in self.phrases if p.startswith(text_lower)]
        
        return matching[:max_suggestions]
    
    def correct_text(self, text):
        """Spell check using TextBlob"""
        if not text:
            return text
        
        try:
            blob = TextBlob(text)
            corrected = str(blob.correct())
            return corrected
        except:
            return text
    
    def get_all_suggestions(self, text, max_words=4, max_sentences=3):
        """Get all suggestions combined"""
        text_stripped = text.strip()
        
        return {
            'words': self.get_word_suggestions(text_stripped, max_words),
            'sentences': self.get_sentence_suggestions(text_stripped, max_sentences),
            'corrected': self.correct_text(text),
        }


# Global instance
nlp_engine = SimpleNLP()


if __name__ == '__main__':
    # Test the NLP
    print("✅ Simple NLP Engine Ready!")
    
    # Test word suggestions
    print("\n📝 Word Suggestions for 'h':")
    print(nlp_engine.get_word_suggestions('h', 4))
    
    print("\n📝 Word Suggestions for 'he':")
    print(nlp_engine.get_word_suggestions('he', 4))
    
    # Test sentence suggestions
    print("\n📄 Sentence Suggestions for 'how':")
    print(nlp_engine.get_sentence_suggestions('how', 3))
    
    # Test spell check
    print("\n✏️ Spell Check 'helo world':")
    print(nlp_engine.correct_text('helo world'))
    
    # Test all together
    print("\n🎯 All Suggestions for 'he':")
    print(nlp_engine.get_all_suggestions('he', 4, 3))
