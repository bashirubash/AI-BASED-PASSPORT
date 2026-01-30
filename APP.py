from PIL import Image, ImageTk
import tkinter as tk
from tkinter import filedialog, colorchooser, messagebox
from tkinter.simpledialog import askinteger
import io
import requests

PASSPORT_SIZE = (413, 531)  # width x height in px for 300dpi
REMOVE_BG_API_KEY = "Qo4ZCW52TNGgmoh3WLPHrFL4"
A4_SIZE = (2480, 3508)  # A4 at 300 DPI
MAX_SLOTS = 30
COLS = 5
ROWS = 6

class PassportApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Passport Background Remover")
        self.root.geometry("600x750")
        self.root.minsize(500, 600)

        # UI Colors
        self.bg_main = "#f0f2f5"
        self.btn_color = "#4a90e2"
        self.btn_hover = "#357ab8"
        self.text_color = "#ffffff"

        self.root.configure(bg=self.bg_main)
        self.image = None
        self.processed_image = None
        self.bg_color = (255, 255, 255)

        # Top frame with buttons
        top_frame = tk.Frame(root, bg=self.bg_main, pady=10)
        top_frame.pack(fill="x")

        self.create_button(top_frame, "Upload Image", self.upload_image).pack(pady=5, fill="x", padx=50)
        self.create_button(top_frame, "Choose Background Color", self.choose_color).pack(pady=5, fill="x", padx=50)
        self.create_button(top_frame, "Process Image", self.process_image).pack(pady=5, fill="x", padx=50)
        self.create_button(top_frame, "Download Passport PNG", self.save_image).pack(pady=5, fill="x", padx=50)
        self.create_button(top_frame, "Generate A4 Passport Sheet", self.generate_sheet).pack(pady=5, fill="x", padx=50)

        # Preview Frame
        self.preview_frame = tk.Frame(root, bg="#dcdcdc", bd=2, relief="ridge")
        self.preview_frame.pack(pady=20, padx=20, fill="both", expand=True)

        self.preview_label = tk.Label(self.preview_frame, bg="#dcdcdc")
        self.preview_label.pack(expand=True)

        self.preview_frame.bind("<Configure>", self.resize_preview)

    # -------------------- UI Helpers --------------------
    def create_button(self, parent, text, command):
        btn = tk.Button(parent, text=text, command=command, bg=self.btn_color, fg=self.text_color,
                        font=("Arial", 12, "bold"), relief="flat", bd=0, padx=10, pady=10, cursor="hand2")
        btn.bind("<Enter>", lambda e: btn.config(bg=self.btn_hover))
        btn.bind("<Leave>", lambda e: btn.config(bg=self.btn_color))
        return btn

    def show_preview(self, img):
        self.display_image = img.copy()
        self.update_preview_image(self.display_image)

    def resize_preview(self, event):
        if hasattr(self, "display_image"):
            frame_width = event.width - 20
            frame_height = event.height - 20
            img = self.display_image.copy()
            img.thumbnail((frame_width, frame_height), Image.LANCZOS)
            self.update_preview_image(img)

    def update_preview_image(self, img):
        tk_img = ImageTk.PhotoImage(img)
        self.preview_label.configure(image=tk_img)
        self.preview_label.image = tk_img

    # -------------------- Image Functions --------------------
    def upload_image(self):
        path = filedialog.askopenfilename(filetypes=[("Images", "*.png *.jpg *.jpeg")])
        if path:
            self.image = Image.open(path).convert("RGBA")
            self.show_preview(self.image)

    def choose_color(self):
        color = colorchooser.askcolor()[0]
        if color:
            self.bg_color = tuple(map(int, color))

    def process_image(self):
        if self.image is None:
            messagebox.showerror("Error", "Please upload an image first")
            return

        try:
            img_bytes = io.BytesIO()
            self.image.save(img_bytes, format="PNG")
            img_bytes.seek(0)

            # Remove.bg API call
            response = requests.post(
                "https://api.remove.bg/v1.0/removebg",
                files={"image_file": img_bytes},
                data={"size": "auto"},
                headers={"X-Api-Key": REMOVE_BG_API_KEY},
                timeout=60
            )

            if response.status_code == 200:
                fg = Image.open(io.BytesIO(response.content)).convert("RGBA")
            else:
                messagebox.showerror("Error", f"Remove.bg API error:\n{response.status_code}\n{response.text}")
                return

            bg = Image.new("RGBA", fg.size, self.bg_color + (255,))
            combined = Image.alpha_composite(bg, fg)
            self.processed_image = combined.resize(PASSPORT_SIZE, Image.LANCZOS)
            self.show_preview(self.processed_image)

        except Exception as e:
            messagebox.showerror("Error", str(e))

    def save_image(self):
        if self.processed_image is None:
            messagebox.showerror("Error", "No processed image to save")
            return

        path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG Image", "*.png")])
        if path:
            self.processed_image.save(path, format="PNG", dpi=(300, 300))
            messagebox.showinfo("Success", "Passport image saved successfully")

    # -------------------- Fixed A4 Sheet Generation --------------------
    def generate_sheet(self):
        if self.processed_image is None:
            messagebox.showerror("Error", "No processed image to generate sheet")
            return

        # Ask how many passports to fill (1–30)
        num_passports = askinteger(
            "Number of Passports",
            f"Enter number of passports to print (1-{MAX_SLOTS}):",
            minvalue=1,
            maxvalue=MAX_SLOTS
        )
        if not num_passports:
            return

        sheet = Image.new("RGBA", A4_SIZE, (255, 255, 255, 255))

        # Fixed padding for standard 5x6 layout
        padding_x = (A4_SIZE[0] - (PASSPORT_SIZE[0] * COLS)) // (COLS + 1)
        padding_y = (A4_SIZE[1] - (PASSPORT_SIZE[1] * ROWS)) // (ROWS + 1)

        count = 0
        for row in range(ROWS):
            for col in range(COLS):
                if count >= num_passports:
                    break
                x = padding_x + col * (PASSPORT_SIZE[0] + padding_x)
                y = padding_y + row * (PASSPORT_SIZE[1] + padding_y)
                sheet.paste(self.processed_image, (x, y))
                count += 1

        path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG Image", "*.png")])
        if path:
            sheet.save(path, dpi=(300, 300))
            messagebox.showinfo("Success", f"A4 passport sheet ({num_passports} printed) saved successfully")


if __name__ == "__main__":
    root = tk.Tk()
    app = PassportApp(root)
    root.mainloop()