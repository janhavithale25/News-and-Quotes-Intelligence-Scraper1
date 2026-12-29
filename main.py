
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import requests
from bs4 import BeautifulSoup
import json
import threading
from datetime import datetime

# ---------------- CONFIGURATION ----------------

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
}

NEWS_URL = "https://www.bbc.com/news"
QUOTES_URL = "https://quotes.toscrape.com/"

# ---------------- MAIN APPLICATION ----------------

class IntelligenceScraper:

    def __init__(self, root):
        self.root = root
        self.root.title("News & Quotes Intelligence Scraper")
        self.root.geometry("1100x720")
        self.root.minsize(850, 600)
        self.root.configure(bg="#101827")

        self.headlines = []
        self.quotes = []

        self.setup_style()
        self.create_interface()

    def setup_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Treeview",
            background="#1e293b",
            foreground="white",
            fieldbackground="#1e293b",
            rowheight=32,
            font=("Segoe UI", 10)
        )
        style.configure(
            "Treeview.Heading",
            background="#334155",
            foreground="white",
            font=("Segoe UI", 10, "bold")
        )

    def create_interface(self):

        header = tk.Frame(self.root, bg="#111c30", height=100)
        header.pack(fill="x")

        tk.Label(
            header,
            text="WEB INTELLIGENCE",
            font=("Segoe UI", 23, "bold"),
            fg="#38bdf8",
            bg="#111c30"
        ).pack(pady=(15, 0))

        tk.Label(
            header,
            text="News Headlines & Inspirational Quotes Extractor",
            font=("Segoe UI", 10),
            fg="#cbd5e1",
            bg="#111c30"
        ).pack(pady=5)

        # Statistics
        stats = tk.Frame(self.root, bg="#101827")
        stats.pack(fill="x", padx=20, pady=15)

        self.news_count = self.create_stat(
            stats, "HEADLINES", "0", "#38bdf8"
        )
        self.quote_count = self.create_stat(
            stats, "QUOTES", "0", "#a78bfa"
        )
        self.status_count = self.create_stat(
            stats, "STATUS", "READY", "#34d399"
        )

        # Buttons
        buttons = tk.Frame(self.root, bg="#101827")
        buttons.pack(fill="x", padx=20, pady=10)

        self.make_button(
            buttons, "Fetch Headlines",
            lambda: self.start_scraping("news"), "#0284c7"
        )

        self.make_button(
            buttons, "Fetch Quotes",
            lambda: self.start_scraping("quotes"), "#7c3aed"
        )

        self.make_button(
            buttons, "Fetch All",
            lambda: self.start_scraping("all"), "#059669"
        )

        self.make_button(
            buttons, "Export JSON",
            self.export_json, "#d97706"
        )

        self.make_button(
            buttons, "Export TXT",
            self.export_txt, "#475569"
        )

        # Search
        search_frame = tk.Frame(self.root, bg="#101827")
        search_frame.pack(fill="x", padx=20, pady=10)

        tk.Label(
            search_frame,
            text="Search:",
            bg="#101827",
            fg="white",
            font=("Segoe UI", 11, "bold")
        ).pack(side="left")

        self.search_var = tk.StringVar()

        search = tk.Entry(
            search_frame,
            textvariable=self.search_var,
            font=("Segoe UI", 11),
            bg="#1e293b",
            fg="white",
            insertbackground="white",
            relief="flat",
            width=35
        )
        search.pack(side="left", padx=10, ipady=7)

        self.search_var.trace_add(
            "write", lambda *args: self.display_results()
        )

        # Results table
        table_frame = tk.Frame(self.root, bg="#101827")
        table_frame.pack(fill="both", expand=True, padx=20, pady=10)

        columns = ("type", "content", "author")

        self.table = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings"
        )

        self.table.heading("type", text="CATEGORY")
        self.table.heading("content", text="HEADLINE / QUOTE")
        self.table.heading("author", text="AUTHOR")

        self.table.column("type", width=120, anchor="center")
        self.table.column("content", width=650)
        self.table.column("author", width=180)

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.table.yview
        )

        self.table.configure(yscrollcommand=scrollbar.set)

        self.table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Footer
        self.status_label = tk.Label(
            self.root,
            text="Ready to collect web data.",
            bg="#111c30",
            fg="#38bdf8",
            font=("Segoe UI", 10),
            anchor="w",
            padx=20,
            pady=12
        )
        self.status_label.pack(fill="x", side="bottom")

    def create_stat(self, parent, title, value, color):

        card = tk.Frame(
            parent, bg="#1e293b",
            padx=25, pady=12
        )
        card.pack(side="left", expand=True, fill="x", padx=5)

        tk.Label(
            card, text=title,
            fg="#94a3b8", bg="#1e293b",
            font=("Segoe UI", 9, "bold")
        ).pack()

        label = tk.Label(
            card, text=value,
            fg=color, bg="#1e293b",
            font=("Segoe UI", 19, "bold")
        )
        label.pack()

        return label

    def make_button(self, parent, text, command, color):

        tk.Button(
            parent,
            text=text,
            command=command,
            bg=color,
            fg="white",
            activebackground="#334155",
            activeforeground="white",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            cursor="hand2",
            padx=13,
            pady=10
        ).pack(side="left", padx=5)

    # ---------------- HTTP REQUEST ----------------

    def get_page(self, url):

        response = requests.get(
            url, headers=HEADERS, timeout=15
        )

        response.raise_for_status()

        return BeautifulSoup(
            response.text, "html.parser"
        )

    # ---------------- HEADLINE EXTRACTION ----------------

    def scrape_news(self):

        soup = self.get_page(NEWS_URL)
        results = []
        seen = set()

        # Inspect headline-related HTML elements
        for tag in soup.select("h1, h2, h3"):

            title = " ".join(tag.get_text(
                " ", strip=True
            ).split())

            if len(title) < 20 or title in seen:
                continue

            seen.add(title)

            link = tag.find("a")

            url = ""

            if link and link.get("href"):
                url = link["href"]

                if url.startswith("/"):
                    url = "https://www.bbc.com" + url

            results.append({
                "type": "Headline",
                "content": title,
                "author": "BBC News",
                "url": url,
                "source": NEWS_URL,
                "date": datetime.now().strftime(
                    "%Y-%m-%d %H:%M"
                )
            })

            if len(results) >= 30:
                break

        return results

    # ---------------- QUOTES EXTRACTION ----------------

    def scrape_quotes(self):

        soup = self.get_page(QUOTES_URL)
        results = []

        for item in soup.select(".quote"):

            quote_tag = item.select_one(".text")
            author_tag = item.select_one(".author")

            if not quote_tag:
                continue

            quote = quote_tag.get_text(strip=True)

            author = (
                author_tag.get_text(strip=True)
                if author_tag else "Unknown"
            )

            tags = [
                t.get_text(strip=True)
                for t in item.select(".tag")
            ]

            results.append({
                "type": "Quote",
                "content": quote,
                "author": author,
                "tags": tags,
                "source": QUOTES_URL,
                "date": datetime.now().strftime(
                    "%Y-%m-%d %H:%M"
                )
            })

        return results

    # ---------------- THREADING ----------------

    def start_scraping(self, mode):

        self.status_count.config(text="WORKING")
        self.status_label.config(
            text="Connecting to website and extracting data..."
        )

        threading.Thread(
            target=self.scraping_worker,
            args=(mode,),
            daemon=True
        ).start()

    def scraping_worker(self, mode):

        try:
            news = []
            quotes = []

            if mode in ("news", "all"):
                news = self.scrape_news()

            if mode in ("quotes", "all"):
                quotes = self.scrape_quotes()

            self.root.after(
                0, lambda: self.finish_scraping(news, quotes)
            )

        except requests.RequestException as error:
            self.root.after(
                0, lambda: self.show_error(
                    "Network error: " + str(error)
                )
            )

        except Exception as error:
            self.root.after(
                0, lambda: self.show_error(
                    "Scraping error: " + str(error)
                )
            )

    def finish_scraping(self, news, quotes):

        self.headlines.extend(news)
        self.quotes.extend(quotes)

        self.headlines = self.unique_records(self.headlines)
        self.quotes = self.unique_records(self.quotes)

        self.news_count.config(text=str(len(self.headlines)))
        self.quote_count.config(text=str(len(self.quotes)))

        self.status_count.config(text="SUCCESS")
        self.status_label.config(
            text=f"Successfully collected {len(news)} headlines "
                 f"and {len(quotes)} quotes."
        )

        self.display_results()

    def unique_records(self, records):

        unique = {}
        for item in records:
            key = (item["type"], item["content"])
            unique[key] = item

        return list(unique.values())

    def show_error(self, error):

        self.status_count.config(text="ERROR")
        self.status_label.config(text=error)
        messagebox.showerror("Scraper Error", error)

    # ---------------- SEARCH AND DISPLAY ----------------

    def display_results(self):

        self.table.delete(*self.table.get_children())

        keyword = self.search_var.get().lower()

        all_data = self.headlines + self.quotes

        for item in all_data:

            if (
                keyword not in item["content"].lower()
                and keyword not in item["author"].lower()
            ):
                continue

            self.table.insert(
                "",
                "end",
                values=(
                    item["type"],
                    item["content"],
                    item["author"]
                )
            )

    # ---------------- EXPORT JSON ----------------

    def export_json(self):

        data = {
            "project": "News & Quotes Intelligence Scraper",
            "generated_at": datetime.now().isoformat(),
            "total_headlines": len(self.headlines),
            "total_quotes": len(self.quotes),
            "headlines": self.headlines,
            "quotes": self.quotes
        }

        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json")]
        )

        if path:
            with open(path, "w", encoding="utf-8") as file:
                json.dump(
                    data, file, indent=4,
                    ensure_ascii=False
                )

            messagebox.showinfo(
                "Export Complete", "JSON file saved successfully!"
            )

    # ---------------- EXPORT TEXT ----------------

    def export_txt(self):

        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt")]
        )

        if not path:
            return

        with open(path, "w", encoding="utf-8") as file:

            file.write("NEWS & QUOTES INTELLIGENCE REPORT\n")
            file.write("=" * 55 + "\n\n")

            file.write("HEADLINES\n")
            file.write("-" * 55 + "\n")

            for item in self.headlines:
                file.write(
                    item["content"] + "\n"
                )

            file.write("\nQUOTES\n")
            file.write("-" * 55 + "\n")

            for item in self.quotes:
                file.write(
                    item["content"] + "\n"
                    + "Author: " + item["author"] + "\n\n"
                )

        messagebox.showinfo(
            "Export Complete", "Text report saved successfully!"
        )


# ---------------- RUN APPLICATION ----------------

if __name__ == "__main__":

    root = tk.Tk()
    app = IntelligenceScraper(root)
    root.mainloop()
