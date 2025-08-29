import whisper
from transformers import pipeline
import os
from pydub import AudioSegment
import tempfile

# Load Whisper
whisper_model = whisper.load_model("base")

# Sentiment analyzer
sentiment_analyzer = pipeline("sentiment-analysis")

def convert_video_to_audio(video_path):
    temp_fd, temp_audio_path = tempfile.mkstemp(suffix=".wav")
    os.close(temp_fd)
    try:
        audio = AudioSegment.from_file(video_path)
        audio.export(temp_audio_path, format="wav")
        return temp_audio_path
    except Exception as e:
        if os.path.exists(temp_audio_path):
            os.remove(temp_audio_path)
        raise RuntimeError(f"Audio extraction failed: {e}")

def transcribe_audio(audio_path):
    try:
        result = whisper_model.transcribe(audio_path)
        return result["text"]
    except Exception as e:
        raise RuntimeError(f"Transcription failed: {e}")

def analyze_sentiment(text):
    try:
        result = sentiment_analyzer(text)
        return result[0]
    except Exception as e:
        raise RuntimeError(f"Sentiment analysis failed: {e}")

def analyze_interview(video_path):
    audio_path = convert_video_to_audio(video_path)
    try:
        transcript = transcribe_audio(audio_path)
        sentiment = analyze_sentiment(transcript)
        return {
            "transcript": transcript,
            "sentiment": sentiment["label"],
            "confidence": round(sentiment["score"] * 100, 2)
        }
    finally:
        if os.path.exists(audio_path):
            os.remove(audio_path)

# Example usage
if __name__ == "__main__":
    result = analyze_interview("sample_interview.mp4")
    print(result)