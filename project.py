from PIL import Image
import pytesseract
import os
import cv2
import shutil
import tkinter as tk
from tkinter import filedialog
from concurrent.futures import ThreadPoolExecutor
from docx import Document  # For saving text to Word

def select_video():
    """Opens a file dialog to select a video file."""
    root = tk.Tk()
    root.withdraw()
    video_path = filedialog.askopenfilename(title="Select a Video File",
                                            filetypes=[("Video Files", "*.mp4;*.avi;*.mov;*.mkv;*.flv")])
    if not video_path:
        print("No file selected. Exiting.")
        exit()
    return video_path

def setup_directory(image_frames):
    """Creates a directory for extracted frames."""
    try:
        shutil.rmtree(image_frames)
    except FileNotFoundError:
        pass
    os.makedirs(image_frames, exist_ok=True)

def save_frame(frame, frame_index, image_frames):
    """Saves a single frame to the directory."""
    frame_path = os.path.join(image_frames, f'frame{frame_index:04d}.png')
    cv2.imwrite(frame_path, frame)

def extract_frames(video_path, image_frames, interval=3):
    """Extract frames from the video at the given interval using a more efficient method."""
    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        print("Error: Could not open video file.")
        return

    fps = int(cap.get(cv2.CAP_PROP_FPS))  # Frames per second
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))  # Total number of frames
    frame_interval = int(interval * fps)  # Convert interval (seconds) to frame count

    print(f"Video FPS: {fps}, Total Frames: {total_frames}, Extracting every {interval} seconds.")

    index = 0
    current_frame = 0

    with ThreadPoolExecutor() as executor:
        while True:
            ret, frame = cap.read()
            if not ret:
                break  # Stop if end of video

            if current_frame % frame_interval == 0:
                executor.submit(save_frame, frame, index, image_frames)  # Save frames in parallel
                print(f"Saved frame {index} at {current_frame} frame position.")
                index += 1

            current_frame += 1

    cap.release()
    cv2.destroyAllWindows()

def extract_text(image_frames):
    """Extract text from frames using Tesseract OCR and save to .txt and .docx files."""
    text_file_path = "extracted_text.txt"
    word_file_path = "extracted_text.docx"

    # Clear previous content
    open(text_file_path, "w", encoding="utf-8").close()
    doc = Document()

    for filename in sorted(os.listdir(image_frames)):
        filepath = os.path.join(image_frames, filename)
        print(f"Processing {filename}...")

        try:
            image = Image.open(filepath)
            text = pytesseract.image_to_string(image, lang='eng')

            # Save to TXT file
            with open(text_file_path, "a", encoding="utf-8") as txt_file:
                txt_file.write(f"Text from {filename}:\n{text}\n{'-'*50}\n")

            # Save to Word file
            doc.add_heading(f"Text from {filename}", level=2)
            doc.add_paragraph(text)
            doc.add_paragraph("-" * 50)

            print(f"Extracted Text:\n{text}\n{'-'*50}")

        except Exception as e:
            print(f"Error processing {filename}: {e}")

    # Save the Word document
    doc.save(word_file_path)
    print(f"\n✅ Extracted text saved to '{text_file_path}' and '{word_file_path}'")

if __name__ == '__main__':
    image_frames = 'image_frames'

    # Select video
    video_path = select_video()

    # Set up directory and process video
    setup_directory(image_frames)
    extract_frames(video_path, image_frames, interval=3)  # Optimized extraction

    # Perform OCR on extracted frames and save to files
    extract_text(image_frames)