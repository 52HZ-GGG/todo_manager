from .app import TodoApp


def main():
    import tkinter as tk
    root = tk.Tk()
    TodoApp(root)
    root.mainloop()
