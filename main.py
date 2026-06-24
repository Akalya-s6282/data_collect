import cv2
import csv
import queue
import threading
from pathlib import Path
import time

# Configuration
IMAGE_DIR = Path("frames")
IMAGE_DIR.mkdir(exist_ok=True)

CSV_FILE = IMAGE_DIR / "timestamps.csv"

# Prevent unlimited memory growth
frame_queue = queue.Queue()
ID = time.strftime("%Y%m%d_%H%M%S")

def capture_frames():
    cap = cv2.VideoCapture(0)
    start_time = time.time()
    frame_count = 0

    if not cap.isOpened():
        print("Could not open camera")
        frame_queue.put(None)
        return

    while True:
        
        ret, frame = cap.read()

        if not ret:
            print("Camera read failed")
            break
        timestamp_ns = time.time_ns()
        frame_count += 1
        if frame_count % 100 == 0:
            print(f"Captured={frame_count}, Queue={frame_queue.qsize()}")
        frame_queue.put((frame.copy(), timestamp_ns))

        cv2.imshow("Camera", frame)

        key = cv2.waitKey(1) & 0xFF
        #To limit the capture to 1 minute, uncomment the following lines
        # if time.time() - start_time >= 60:
        #     elapsed = time.time() - start_time
        #     print("1 minute completed")
        #     break
        # Press Q to stop
        if key == ord("q"):
            elapsed = time.time() - start_time
            break

        # Or close window
        if cv2.getWindowProperty("Camera", cv2.WND_PROP_VISIBLE) < 1:
            elapsed = time.time() - start_time
            break
    print(f"Captured {frame_count} frames")
    print(f"Average FPS: {frame_count / elapsed:.2f}")
    print(f"Images saved with run ID: {ID}")
    cap.release()
    cv2.destroyAllWindows()

    # Signal writer thread to finish
    frame_queue.put(None)


def writer():
    image_count = 0
    with open(CSV_FILE, "a", newline="") as csv_file:
        csv_writer = csv.writer(csv_file)

        if csv_file.tell() == 0:
            csv_writer.writerow(["filename", "timestamp"])

        while True:
            item = frame_queue.get()

            if item is None:
                frame_queue.task_done()
                break

            frame, timestamp_ns = item

            filename = f"{ID}_{image_count:06d}.jpg"
            image_count += 1

            filepath = IMAGE_DIR / filename

            cv2.imwrite(str(filepath), frame)

            csv_writer.writerow([
                filename,
                timestamp_ns
            ])

            csv_file.flush()

            frame_queue.task_done()


capture_thread = threading.Thread(
    target=capture_frames
)

writer_thread = threading.Thread(
    target=writer
)

capture_thread.start()
writer_thread.start()

capture_thread.join()

# Wait until queue is empty
frame_queue.join()

writer_thread.join()

print("All frames saved. Exiting.")