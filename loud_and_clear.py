import os
import subprocess
import torch
import torchaudio
from tqdm import tqdm
from df.enhance import enhance, init_df, load_audio, save_audio

# 1. TELL TORCHAUDIO TO USE SOUNDFILE BACKEND
torchaudio.set_audio_backend("soundfile")


def process_studio_video(input_path, output_path):
    temp_audio = "temp_raw.wav"
    temp_enhanced = "temp_enhanced.wav"
    temp_loud = "temp_loud.wav"

    if not os.path.exists(input_path):
        print(f"❌ Error: {input_path} not found.")
        return

    try:
        # --- 1. EXTRACTION ---
        print(f"\n[1/4] 🎵 Extracting Audio from {os.path.basename(input_path)}...")
        # We force 16000Hz or 48000Hz for DeepFilterNet
        subprocess.run([
            'ffmpeg', '-i', input_path,
            '-vn', '-acodec', 'pcm_s16le', '-ar', '48000', '-ac', '1',
            temp_audio, '-y'
        ], check=True, capture_output=True)

        # --- 2. AI ENHANCEMENT ---
        print("[2/4] 🧠 AI Noise Removal & Voice Reconstruction...")
        # Initialize model
        model, df_state, _ = init_df()

        # Load audio using DeepFilterNet's own loader (which uses torchaudio)
        audio, _ = load_audio(temp_audio, sr=df_state.sr())

        print(f"      Audio Loaded. Duration: {audio.shape[-1] / df_state.sr():.2f} seconds")

        with tqdm(total=100, desc="      AI Processing") as pbar:
            enhanced = enhance(model, df_state, audio)
            pbar.update(100)

        save_audio(temp_enhanced, enhanced, df_state.sr())

        # --- 3. LOUDNESS BOOST ---
        print("[3/4] 🔊 Boosting Voice Volume (Studio Normalization)...")
        # I=-16 is the standard loudness for YouTube/Web
        subprocess.run([
            'ffmpeg', '-i', temp_enhanced,
            '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11',
            temp_loud, '-y'
        ], check=True, capture_output=True)

        # --- 4. FINAL MERGE ---
        print(f"[4/4] 🎬 Saving Final Video to: {output_path}")
        # -c:v copy ensures your .mov quality is 100% original
        subprocess.run([
            'ffmpeg', '-i', input_path, '-i', temp_loud,
            '-map', '0:v:0', '-map', '1:a:0',
            '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
            output_path, '-y'
        ], check=True, capture_output=True)

        print("\n✨ Done! Your video is ready with loud, clear audio.")

    except Exception as e:
        print(f"\n❌ Error: {e}")
    finally:
        # Cleanup
        for f in [temp_audio, temp_enhanced, temp_loud]:
            if os.path.exists(f): os.remove(f)


if __name__ == "__main__":
    # Ensure this matches your filename!
    process_studio_video("media/input.mov", "media/output.mp4")