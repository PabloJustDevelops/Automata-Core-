import sounddevice as sd
import numpy as np
import speech_recognition as sr
import scipy.io.wavfile as wav
import io

def test_mic():
    fs = 44100  # Sample rate
    seconds = 5  # Duration of recording

    print("Grabando 5 segundos...")
    myrecording = sd.rec(int(seconds * fs), samplerate=fs, channels=1, dtype='int16')
    sd.wait()  # Wait until recording is finished
    print("Grabación finalizada")
    
    # Guardar en memoria (BytesIO) como WAV
    byte_io = io.BytesIO()
    wav.write(byte_io, fs, myrecording)
    byte_io.seek(0)
    
    r = sr.Recognizer()
    try:
        with sr.AudioFile(byte_io) as source:
            audio = r.record(source)  # read the entire audio file
            
        print("Reconociendo...")
        try:
            text = r.recognize_google(audio, language="es-ES")
            print("Google Speech Recognition thinks you said: " + text)
        except sr.UnknownValueError:
            print("Google Speech Recognition could not understand audio")
        except sr.RequestError as e:
            print("Could not request results from Google Speech Recognition service; {0}".format(e))
    except Exception as e:
        print(f"Error procesando audio: {e}")

if __name__ == "__main__":
    test_mic()