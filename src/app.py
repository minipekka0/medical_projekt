# Author: Matouš Tůma
import multiprocessing
import os
import time
import tkinter as tk
from tkinter import filedialog, scrolledtext

from excel import save_excel
from rules import find_problems, load_rules, schedule_to_text
from scheduler import MAX_SAVED, start_workers, write_log


class App:
    """The window only controls the worker processes, it never searches itself.
    That is why the buttons work even during a long search."""

    def __init__(self, window):
        self.window = window
        self.processes = []
        self.schedules = []
        window.title("Doctor Shift Scheduler")
        window.protocol("WM_DELETE_WINDOW", self.quit)
        self.create_settings()
        self.create_buttons()
        self.state_label = tk.Label(window, text="Ready", anchor="w", font=("Arial", 11, "bold"))
        self.state_label.pack(fill="x", padx=8)
        self.output = scrolledtext.ScrolledText(window, width=100, height=28, font=("Courier New", 10))
        self.output.pack(fill="both", expand=True, padx=8, pady=8)
        self.show("Choose the rules and what to find, then press Start.")
        self.refresh()

    def create_settings(self):
        self.file = tk.StringVar(value="rules/vo1.json")
        self.mode = tk.StringVar(value="ALL")
        self.limit = tk.StringVar(value="10")
        self.timeout = tk.StringVar(value="30")
        self.worker_count = tk.StringVar(value=str(os.cpu_count()))

        frame = tk.Frame(self.window)
        frame.pack(fill="x", padx=8, pady=8)
        tk.Label(frame, text="Rules:").grid(row=0, column=0, sticky="w")
        tk.Entry(frame, textvariable=self.file, width=50).grid(row=0, column=1, columnspan=2, sticky="w")
        tk.Button(frame, text="Browse...", command=self.browse).grid(row=0, column=3)
        tk.Label(frame, text="Find:").grid(row=1, column=0, sticky="w")
        tk.Radiobutton(frame, text="all schedules", variable=self.mode, value="ALL").grid(row=1, column=1, sticky="w")
        tk.Radiobutton(frame, text="this many schedules:", variable=self.mode, value="LIMIT").grid(
            row=2, column=1, sticky="w")
        tk.Entry(frame, textvariable=self.limit, width=8).grid(row=2, column=2, sticky="w")
        tk.Radiobutton(frame, text="as many as possible in seconds:", variable=self.mode, value="TIMEOUT").grid(
            row=3, column=1, sticky="w")
        tk.Entry(frame, textvariable=self.timeout, width=8).grid(row=3, column=2, sticky="w")
        tk.Label(frame, text="Worker processes:").grid(row=4, column=0, sticky="w")
        tk.Entry(frame, textvariable=self.worker_count, width=8).grid(row=4, column=1, sticky="w")

    def create_buttons(self):
        frame = tk.Frame(self.window)
        frame.pack(fill="x", padx=8)
        self.add_button(frame, "Start", self.start)
        self.add_button(frame, "Status", self.show_status)
        self.add_button(frame, "Pause", self.pause)
        self.add_button(frame, "Resume", self.resume)
        self.add_button(frame, "Restart", self.restart)
        self.add_button(frame, "Excel", self.export_to_excel)
        self.add_button(frame, "Quit", self.quit)

    def add_button(self, frame, text, command):
        tk.Button(frame, text=text, width=10, command=command).pack(side="left", padx=2, pady=4)

    def show(self, text):
        self.output.insert("end", f"{time.strftime('%H:%M:%S')}  {text}\n\n")
        self.output.see("end")

    def is_active(self):
        """Is there a search, running or paused?"""
        return len(self.processes) > 0

    def browse(self):
        path = filedialog.askopenfilename(initialdir="rules", filetypes=[("Rules", "*.json")])
        if path != "":                  # empty = the user pressed Cancel
            self.file.set(path)

    def start(self):
        if self.is_active():
            self.show("The search is already running. Use Restart to start again.")
            return
        self.schedules = []             # Excel must not mix old schedules with new rules
        try:
            self.rules = load_rules(self.file.get())
            worker_count = int(self.worker_count.get())
            self.max_found = 0              # 0 = no limit
            self.max_seconds = 0
            if self.mode.get() == "LIMIT":
                self.max_found = int(self.limit.get())
            if self.mode.get() == "TIMEOUT":
                self.max_seconds = float(self.timeout.get())
            if worker_count < 1 or self.max_found < 0 or self.max_seconds < 0:
                raise ValueError("numbers must be positive")
        except (OSError, ValueError, KeyError, TypeError) as error:     # no file, bad number, missing rule
            self.show(f"Cannot start, check the rules and the numbers: {error!r}")
            return
        if self.rules.get("allow_24_hours", False):
            self.show("Warning: these rules allow a doctor to work 24 hours without rest. Is it ethical?")
        problems = find_problems(self.rules)
        if len(problems) > 0:
            self.show("No schedule exists:\n" + "\n".join(problems))
            return
        # The process id makes the name unique even when two programs run at once.
        self.run_name = f"{time.strftime('%Y-%m-%d_%H-%M-%S')}_{os.getpid()}"
        self.log(f"Start: {self.file.get()}, find {self.mode.get()}, {worker_count} workers")
        self.processes, self.shared = start_workers(self.rules, worker_count, self.max_found, self.run_name)
        self.seconds = 0
        self.last_refresh = time.time()

    def log(self, text):
        """Show the text in the window and also write it to the log of the main process."""
        self.show(text)
        write_log(f"{self.run_name}_main", text)

    def show_status(self):
        if not self.is_active():
            self.show("Nothing is running.")
            return
        text = self.state_label["text"]
        for number in range(len(self.processes)):
            process = self.processes[number]
            if not process.is_alive():
                state = "finished"
            elif self.shared["running"].is_set():
                state = "searching"
            else:
                state = "paused"
            tasks_done = self.shared["tasks_done"][number]
            found = self.shared["found_by"][number]
            text += f"\n{process.name} (process {process.pid}): {state}, {tasks_done} tasks done, {found} found"
        self.log(text)

    def pause(self):
        if self.is_active() and self.shared["running"].is_set():
            self.shared["running"].clear()
            self.log("Paused")

    def resume(self):
        if self.is_active() and not self.shared["running"].is_set():
            self.shared["running"].set()
            self.log("Resumed")

    def restart(self):
        self.stop_workers()
        self.start()

    def export_to_excel(self):
        """Save the schedules of the last search as an Excel file and open it."""
        if self.is_active():
            self.show("Wait until the search ends, then export it to Excel.")
            return
        if len(self.schedules) == 0:
            self.show("There is nothing to export. Find some schedules first.")
            return
        path = f"results/{self.run_name}.xlsx"
        try:
            save_excel(path, self.rules, self.schedules)
        except OSError as error:        # Excel locks a file that is open
            self.show(f"Cannot save {path}. If it is open in Excel, close it first. ({error})")
            return
        self.log(f"{len(self.schedules)} schedules exported to {path}")
        try:
            os.startfile(os.path.abspath(path))         # the same as a double-click on the file
        except (AttributeError, OSError):               # not Windows, or Excel is not installed
            self.show("The file could not be opened automatically, open it from the folder results.")

    def quit(self):
        self.stop_workers()
        self.window.destroy()

    def stop_workers(self):
        for process in self.processes:
            process.terminate()
        if self.is_active():
            self.shared["tasks"].cancel_join_thread()   # the program must not wait for tasks nobody will take
        self.processes = []

    def refresh(self):
        """Runs every 200 ms while the window is open."""
        if self.is_active():
            self.check_search()
        self.window.after(200, self.refresh)

    def check_search(self):
        """Collect results, update the state line and recognise the end of the search."""
        all_ended = True
        crashed = False
        for process in self.processes:
            if process.is_alive():
                all_ended = False
            elif process.exitcode != 0:
                crashed = True

        while not self.shared["results"].empty():
            self.schedules.append(self.shared["results"].get())

        now = time.time()
        if self.shared["running"].is_set():
            state = "Searching"
            self.seconds += now - self.last_refresh     # time of a pause does not count
        else:
            state = "Paused"
        self.last_refresh = now

        found = self.shared["found"].value
        tasks_done = sum(self.shared["tasks_done"])
        self.state_label["text"] = (f"{state}: {found} schedules found, {self.seconds:.1f} s, "
                                    f"{tasks_done} of {self.shared['task_count']} tasks done")

        limit_reached = self.max_found > 0 and found >= self.max_found
        all_received = len(self.schedules) >= min(found, MAX_SAVED)     # the last ones may still be in the queue
        if limit_reached and all_received:
            self.finish("the limit was reached")
        elif crashed:
            self.finish("a worker process crashed, the result is NOT complete")
        elif all_ended:
            self.finish("everything was searched, the result is complete")
        elif self.max_seconds > 0 and self.seconds >= self.max_seconds:
            self.finish("time is up, there may be more schedules")

    def finish(self, reason):
        self.show_status()
        self.stop_workers()
        self.schedules.sort()
        found = self.shared["found"].value
        self.state_label["text"] = f"Finished: {found} schedules found, {self.seconds:.1f} s"
        os.makedirs("results", exist_ok=True)
        path = f"results/{self.run_name}.txt"
        with open(path, "w", encoding="utf-8") as file:
            file.write(f"{self.file.get()}: {found} schedules found, {reason}\n\n")
            for number, schedule in self.schedules:
                file.write(schedule_to_text(self.rules, schedule, number) + "\n")
        self.log(f"Finished: {reason}.\n{found} schedules found, {len(self.schedules)} saved in {path}")
        if len(self.schedules) > 0:
            number, schedule = self.schedules[0]
            self.show("Example:\n" + schedule_to_text(self.rules, schedule, number))



# Without this "if", every worker would open its own window.
if __name__ == "__main__":
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))    #  project folder
    root = tk.Tk()
    App(root)
    root.mainloop()
