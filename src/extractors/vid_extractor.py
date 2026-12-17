from pathlib import Path
import subprocess
import tempfile
from faster_whisper import WhisperModel

_model = None                                               


def _get_model():
    global _model
    if _model is None:
        _model = WhisperModel("base", device="cpu", compute_type="int8")
    return _model


def extract_video(filepath):
    filepath = Path(filepath)
    records = []
    errors = []
    warnings = []                                           

    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            audio_path = Path(temp_dir) / "audio.wav"

            # extract audio
            subprocess.run([
                "ffmpeg", "-y",
                "-i", str(filepath),
                "-vn", "-ac", "1", "-ar", "16000",
                str(audio_path)
            ], check=True, capture_output=True, timeout=120)    

            # transcription 
            segments, info = _get_model().transcribe(
                str(audio_path),
                language="en",                                 
                vad_filter=True
            )

            for segment in segments:
                text = segment.text.strip()

                if text:
                    records.append({
                        "text": text,
                        "metadata": {
                            "source_file": filepath.name,
                            "doc_id": filepath.stem,
                            "file_type": "mp4",
                            "page_number": None,
                            "start_time": round(segment.start, 3),
                            "end_time": round(segment.end, 3),
                            "content_type": "transcription",
                            "item_index": None
                        }
                    })

        if not records:                                    
            warnings.append("No speech detected in the audio")

    except subprocess.CalledProcessError as e:
        stderr = e.stderr.decode(errors="replace").strip()
        if "does not contain any stream" in stderr:         #no audio track at all
            warnings.append("Video has no audio track")
        else:                                              
            last_line = stderr.splitlines()[-1] if stderr else "unknown error"
            errors.append(f"ffmpeg failed: {last_line}")

    except FileNotFoundError:                      
        errors.append("ffmpeg is not installed or not on PATH")

    except subprocess.TimeoutExpired:                       
        errors.append("ffmpeg timed out")

    except Exception as e:                                  
        errors.append(f"Could not transcribe video: {e}")

    
    if not errors and not warnings:
        status = "ok"
    elif errors and not records:
        status = "failed"
    else:
        status = "warning"

    return {
        "records": records,
        "errors": errors,
        "warnings": warnings,
        "status": status
    }