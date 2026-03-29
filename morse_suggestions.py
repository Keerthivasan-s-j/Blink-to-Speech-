# Word Dictionary and Suggestions Engine with NLP
import json
from collections import Counter
import re

try:
    import nltk
    from nltk.corpus import words
    from nltk.tokenize import word_tokenize
    from nltk.probability import FreqDist
    NLTK_AVAILABLE = True
    try:
        words.words()
    except:
        nltk.download('words', quiet=True)
        NLTK_AVAILABLE = True
except:
    NLTK_AVAILABLE = False

class SuggestionEngine:
    def __init__(self):
        # High-frequency English words (Zipf's law - 100 most common)
        self.common_words = [
            'the', 'be', 'to', 'of', 'and', 'a', 'in', 'that', 'have', 'i',
            'it', 'for', 'not', 'on', 'with', 'he', 'as', 'you', 'do', 'at',
            'this', 'but', 'his', 'by', 'from', 'is', 'was', 'are', 'can', 'will',
            'my', 'one', 'all', 'would', 'there', 'their', 'what', 'so', 'up', 'out',
            'if', 'about', 'who', 'get', 'which', 'go', 'me', 'when', 'make', 'see',
            'him', 'time', 'no', 'just', 'him', 'know', 'take', 'people', 'into', 'year',
            'your', 'good', 'some', 'could', 'them', 'like', 'other', 'than', 'then', 'now',
            'look', 'only', 'come', 'its', 'over', 'think', 'also', 'back', 'after', 'use'
        ]

        # Context-aware word pairs (word -> list of likely next words)
        self.word_pairs = {
            'hello': ['there', 'world', 'friend', 'everyone', 'how'],
            'hi': ['there', 'everyone', 'friend', 'how', 'how are you'],
            'how': ['are', 'is', 'about', 'are you', 'can i'],
            'what': ['is', 'are', 'about', 'time', 'is your name'],
            'when': ['are', 'can', 'will', 'do', 'is'],
            'where': ['are', 'is', 'can', 'do', 'have'],
            'why': ['are', 'is', 'did', 'do', 'are you'],
            'thank': ['you', 'you so much', 'for'],
            'thanks': ['for', 'a lot', 'very much'],
            'i': ['am', 'have', 'can', 'need', 'want', 'would', 'think', 'know', 'like'],
            'you': ['are', 'can', 'have', 'need', 'should', 'would', 'will', 'could'],
            'he': ['is', 'was', 'can', 'will', 'would', 'could', 'has'],
            'she': ['is', 'was', 'can', 'will', 'would', 'could', 'has'],
            'it': ['is', 'was', 'can', 'will', 'would', 'could', 'has'],
            'we': ['are', 'can', 'have', 'need', 'should', 'would', 'will'],
            'they': ['are', 'can', 'have', 'will', 'would', 'could', 'do'],
            'can': ['you', 'i', 'we', 'help', 'do', 'you help'],
            'please': ['help', 'wait', 'send', 'call', 'come'],
            'good': ['morning', 'afternoon', 'evening', 'night', 'bye'],
            'help': ['me', 'you', 'please', 'us', 'them'],
            'need': ['you', 'me', 'help', 'to', 'water', 'medicine'],
            'want': ['you', 'me', 'to', 'something', 'help'],
            'get': ['me', 'you', 'help', 'water', 'medicine', 'someone'],
            'do': ['you', 'i', 'we', 'need', 'something'],
            'make': ['me', 'you', 'it', 'something', 'help'],
            'take': ['me', 'you', 'water', 'medicine', 'break'],
            'go': ['away', 'home', 'to', 'please', 'now'],
            'come': ['here', 'now', 'close', 'help', 'please'],
            'is': ['it', 'there', 'this', 'your', 'my', 'okay'],
            'are': ['you', 'we', 'they', 'okay', 'ready'],
            'have': ['you', 'i', 'we', 'any', 'something'],
            'time': ['to', 'for', 'please', 'now', 'get'],
            'water': ['please', 'now', 'help', 'get', 'need'],
            'medicine': ['please', 'now', 'help', 'get', 'need'],
            'pain': ['help', 'please', 'medicine', 'water', 'get'],
            'feeling': ['okay', 'good', 'bad', 'better', 'worse'],
            'call': ['me', 'someone', 'help', 'please', 'doctor']
        }
        
        # Sentence starters (high confidence)
        self.sentence_starts = [
            'Hello', 'Hi', 'How', 'What', 'When', 'Where', 'Why',
            'I', 'You', 'Can', 'Could', 'Would', 'Please', 'Thank',
            'Good', 'Help', 'Need', 'Want', 'Get', 'Do'
        ]
        
        # Build quick lookup by first letter
        self.words_by_first_letter = {}
        for word in self.common_words:
            first_char = word[0].lower()
            if first_char not in self.words_by_first_letter:
                self.words_by_first_letter[first_char] = []
            self.words_by_first_letter[first_char].append(word)

    def get_suggestions(self, partial_word):
        """Get word suggestions based on partial input - optimized for speed"""
        if not partial_word or len(partial_word) == 0:
            return self.sentence_starts[:8]  # Return top 8 sentence starters
        
        partial_lower = partial_word.lower()
        first_char = partial_lower[0]
        
        # Quick lookup in common words
        matching = [w for w in self.common_words if w.startswith(partial_lower)]
        
        # If NLTK available, add more words
        if NLTK_AVAILABLE and len(matching) < 8:
            try:
                from nltk.corpus import words as nltk_words
                all_words = nltk_words.words()
                additional = [w.lower() for w in all_words 
                             if w.lower().startswith(partial_lower) and w.lower() not in matching]
                matching.extend(additional[:5])
            except:
                pass
        
        return matching[:8]  # Return top 8 suggestions

    def get_next_word_suggestions(self, current_text):
        """Get intelligent next word suggestions based on context"""
        if not current_text:
            return self.sentence_starts[:8]
        
        # Get last word
        words = current_text.strip().split()
        if not words:
            return self.sentence_starts[:8]
        
        last_word = words[-1].rstrip('.,!?;:').lower()
        
        # return context-aware suggestions
        if last_word in self.word_pairs:
            return self.word_pairs[last_word][:8]
        
        # Fallback: return common words starting with likely continuation
        if len(words) >= 2:
            second_last = words[-2].lower()
            if second_last in ['i', 'you', 'he', 'she', 'we', 'they']:
                return ['am', 'are', 'is', 'have', 'can', 'need', 'want']
            elif second_last in ['the', 'a', 'an']:
                return [w for w in self.common_words if len(w) > 2][:8]
        
        return self.common_words[:8]

    def rank_suggestions_by_frequency(self, suggestions, context_text=""):
        """Rank suggestions by word frequency and context relevance"""
        if not suggestions:
            return []
        
        # Weight by position in common words (more common = higher rank)
        ranked = []
        for word in suggestions:
            if word in self.common_words:
                rank = len(self.common_words) - self.common_words.index(word)
            else:
                rank = 1
            ranked.append((word, rank))
        
        # Sort by rank descending
        ranked.sort(key=lambda x: x[1], reverse=True)
        return [w for w, _ in ranked[:8]]

    def complete_word(self, partial_word, suggestion):
        """Complete partial word with suggestion"""
        return suggestion

    def add_word_to_dictionary(self, word):
        """Add custom word to common words list if not present"""
        if word and word.lower() not in self.common_words:
            self.common_words.append(word.lower())
            first_char = word[0].lower()
            if first_char not in self.words_by_first_letter:
                self.words_by_first_letter[first_char] = []
            self.words_by_first_letter[first_char].append(word.lower())

