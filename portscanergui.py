import socket
import threading
import queue
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

COMMON_PORTS = {
    21: 'FTP', 22: 'SSH', 23: 'Telnet', 25: 'SMTP',
    53: 'DNS', 80: 'HTTP', 110: 'POP3', 143: 'IMAP',
    443: 'HTTPS', 3306: 'MySQL', 3389: 'RDP',
    5900: 'VNC', 8080: 'HTTP-Alt'
}

class PortScanner:
    def __init__(self, target, start_port, end_port, result_queue):
        self.target = target
        self.start_port = start_port
        self.end_port = end_port
        self.result_queue = result_queue
        self.stop_flag = threading.Event()
        self.timeout = 0.5

    def scan_port(self, port, sem):
        if self.stop_flag.is_set():
            sem.release()
            return
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(self.timeout)
            result = s.connect_ex((self.target, port))
            if result == 0:
                service = COMMON_PORTS.get(port, 'Unknown')
                self.result_queue.put((port, service))
            s.close()
        except:
            pass
        finally:
            sem.release()

    def start(self):
        sem = threading.Semaphore(100)
        for port in range(self.start_port, self.end_port + 1):
            if self.stop_flag.is_set():
                break
            sem.acquire()
            t = threading.Thread(target=self.scan_port, args=(port, sem))
            t.daemon = True
            t.start()

    def stop(self):
        self.stop_flag.set()


class ScannerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Port Scanner GUI")
        self.root.geometry("700x500")

        self.result_queue = queue.Queue()
        self.scanner = None

        self.create_widgets()

    def create_widgets(self):
        frame = tk.Frame(self.root)
        frame.pack(pady=10)

        tk.Label(frame, text="Target").grid(row=0, column=0)
        self.target_entry = tk.Entry(frame)
        self.target_entry.grid(row=0, column=1)

        tk.Label(frame, text="Start Port").grid(row=0, column=2)
        self.start_entry = tk.Entry(frame, width=5)
        self.start_entry.insert(0, "1")
        self.start_entry.grid(row=0, column=3)

        tk.Label(frame, text="End Port").grid(row=0, column=4)
        self.end_entry = tk.Entry(frame, width=5)
        self.end_entry.insert(0, "1024")
        self.end_entry.grid(row=0, column=5)

        tk.Button(self.root, text="Start Scan", command=self.start_scan).pack(pady=5)
        tk.Button(self.root, text="Stop", command=self.stop_scan).pack(pady=5)
        tk.Button(self.root, text="Save Results", command=self.save_results).pack(pady=5)

        self.progress = ttk.Progressbar(self.root, length=400)
        self.progress.pack(pady=5)

        self.text = tk.Text(self.root)
        self.text.pack(expand=True, fill='both')

    def start_scan(self):
        target = self.target_entry.get()
        start = int(self.start_entry.get())
        end = int(self.end_entry.get())

        try:
            ip = socket.gethostbyname(target)
        except:
            messagebox.showerror("Error", "Invalid Host")
            return

        self.text.insert(tk.END, f"Scanning {target} ({ip})\n")

        self.scanner = PortScanner(ip, start, end, self.result_queue)
        threading.Thread(target=self.scanner.start, daemon=True).start()

        self.update_results()

    def update_results(self):
        while not self.result_queue.empty():
            port, service = self.result_queue.get()
            self.text.insert(tk.END, f"[+] Port {port} ({service}) is open\n")
        self.root.after(100, self.update_results)

    def stop_scan(self):
        if self.scanner:
            self.scanner.stop()
            self.text.insert(tk.END, "\nScan stopped\n")

    def save_results(self):
        file = filedialog.asksaveasfilename(defaultextension=".txt")
        if file:
            with open(file, 'w') as f:
                f.write(self.text.get("1.0", tk.END))


if __name__ == "__main__":
    root = tk.Tk()
    app = ScannerGUI(root)
    root.mainloop()
