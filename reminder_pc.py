# -*- coding: utf-8 -*-
"""
定时提醒 · 电脑版
到点响铃 + 全屏弹窗提示。纯 Python + tkinter，不依赖任何第三方库。
运行：双击 启动.bat，或 python reminder_pc.py
"""

import json
import os
import sys
import time
import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

try:
    import winsound
except Exception:
    winsound = None

APP_NAME = "定时提醒"
BG = "#F4F6FB"
CARD = "#FFFFFF"
PRIMARY = "#3949AB"
PRIMARY2 = "#5C6BC0"
DEEP = "#1A237E"
ACCENT = "#F57C00"
RED = "#C62828"
GREEN = "#2E7D32"
SUB = "#757575"
TXT = "#212121"


def config_dir():
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    else:
        base = os.path.join(os.path.expanduser("~"), ".config")
    p = os.path.join(base, "DoubaoReminder")
    os.makedirs(p, exist_ok=True)
    return p


CONFIG = os.path.join(config_dir(), "config.json")


# 字体：Windows 用雅黑，其他系统自动挑一个可用的中文字体
FONT = "Microsoft YaHei UI"


def resolve_font(root):
    global FONT
    try:
        import tkinter.font as tkfont
        fams = set(tkfont.families(root))
        for c in ("Microsoft YaHei UI", "Microsoft YaHei", "PingFang SC",
                  "Noto Sans CJK SC", "Noto Sans CJK TC", "Noto Sans CJK JP",
                  "WenQuanYi Micro Hei", "DejaVu Sans"):
            if c in fams:
                FONT = c
                return
    except Exception:
        pass


def load_config():
    try:
        with open(CONFIG, "r", encoding="utf-8") as f:
            d = json.load(f)
        if not isinstance(d, dict):
            return {"reminders": [], "sound": ""}
        d.setdefault("reminders", [])
        d.setdefault("sound", "")
        return d
    except Exception:
        return {"reminders": [], "sound": ""}


def save_config(d):
    try:
        with open(CONFIG, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print("保存失败:", e)


class Reminder(object):
    def __init__(self, when, text):
        self.when = when          # datetime
        self.text = text

    def to_dict(self):
        return {"when": self.when.strftime("%Y-%m-%d %H:%M"), "text": self.text}

    @staticmethod
    def from_dict(d):
        try:
            return Reminder(datetime.datetime.strptime(d["when"], "%Y-%m-%d %H:%M"),
                            d.get("text", ""))
        except Exception:
            return None


class App(object):
    def __init__(self, root):
        self.root = root
        self.cfg = load_config()
        self.reminders = [r for r in (Reminder.from_dict(x) for x in self.cfg["reminders"]) if r]
        self.selected = None
        self.test_target = None
        self.test_fire_at = 0
        self.ringing = False
        self.alert = None
        self.bell_job = None

        resolve_font(root)

        root.title(APP_NAME)
        root.geometry("560x760")
        root.minsize(520, 680)
        root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.build_ui()
        self.refresh_list()
        self.tick()

    # ---------------- 界面 ----------------
    def build_ui(self):
        head = tk.Frame(self.root, bg=PRIMARY)
        head.pack(fill="x")
        tk.Label(head, text="定时提醒", bg=PRIMARY, fg="white",
                 font=(FONT, 20, "bold")).pack(pady=(16, 2))
        tk.Label(head, text="到点响铃 + 全屏弹窗提示", bg=PRIMARY, fg="#D7DCF5",
                 font=(FONT, 10)).pack(pady=(0, 16))

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=16, pady=12)

        # 倒计时条
        self.banner = tk.Label(body, text="", bg="#FFF3E0", fg="#E65100",
                               font=(FONT, 11, "bold"),
                               anchor="w", justify="left", padx=12, pady=8)

        # 时间 + 内容
        card1 = tk.Frame(body, bg=CARD, padx=14, pady=12)
        card1.pack(fill="x")
        self.card1 = card1

        row1 = tk.Frame(card1, bg=CARD)
        row1.pack(fill="x")
        tk.Label(row1, text="提醒时间", bg=CARD, fg=TXT,
                 font=(FONT, 11)).pack(side="left")

        self.hour = tk.StringVar(value="08")
        self.minute = tk.StringVar(value="00")
        tk.Entry(row1, width=3, textvariable=self.hour, font=("Consolas", 16, "bold"),
                 justify="center", relief="solid", bd=1, bg="#F7F8FC").pack(
                 side="left", padx=(10, 2), ipady=2)
        tk.Label(row1, text=":", bg=CARD, fg=TXT,
                 font=("Consolas", 16, "bold")).pack(side="left")
        tk.Entry(row1, width=3, textvariable=self.minute, font=("Consolas", 16, "bold"),
                 justify="center", relief="solid", bd=1, bg="#F7F8FC").pack(
                 side="left", padx=(2, 6), ipady=2)

        ttk.Button(row1, text="1分钟后", width=8,
                   command=self.set_soon).pack(side="left", padx=2)

        self.date_var = tk.StringVar(value="今天")
        self.date_offset = 0
        ttk.Button(row1, text="明天", width=6,
                   command=self.toggle_tomorrow).pack(side="right", padx=4)
        tk.Label(row1, textvariable=self.date_var, bg=CARD, fg=PRIMARY,
                 font=(FONT, 10, "bold")).pack(side="right")

        row2 = tk.Frame(card1, bg=CARD)
        row2.pack(fill="x", pady=(12, 0))
        tk.Label(row2, text="提醒内容", bg=CARD, fg=TXT,
                 font=(FONT, 11)).pack(side="left")
        self.entry = tk.Entry(row2, font=(FONT, 12), relief="solid", bd=1,
                              bg="#F7F8FC", fg=TXT)
        self.entry.pack(side="left", fill="x", expand=True, padx=(10, 0), ipady=5)
        self.entry.insert(0, "")
        self.entry.bind("<Return>", lambda e: self.add())

        # 按钮组
        row3 = tk.Frame(body, bg=BG)
        row3.pack(fill="x", pady=(12, 0))
        self.btn_add = self.big_btn(row3, "＋ 添加提醒", PRIMARY, self.add)
        self.btn_add.pack(side="left", fill="x", expand=True, padx=(0, 4))
        self.btn_test = self.big_btn(row3, "▶ 10秒后测试", ACCENT, self.start_test)
        self.btn_test.pack(side="left", fill="x", expand=True, padx=(4, 0))

        # 铃声大按钮
        ring_card = tk.Frame(body, bg=PRIMARY2, padx=14, pady=12)
        ring_card.pack(fill="x", pady=(14, 0))
        tk.Button(ring_card, text="🎵  添加铃声", font=(FONT, 15, "bold"),
                  bg="#7B1FA2", fg="white", activebackground="#6A1B9A",
                  activeforeground="white", relief="flat", cursor="hand2",
                  command=self.pick_sound).pack(fill="x", ipady=8)
        self.sound_label = tk.Label(ring_card, text=self.sound_text(), bg=PRIMARY2,
                                    fg="#E1D5F0", font=(FONT, 10))
        self.sound_label.pack(pady=(8, 0))
        sub = tk.Frame(ring_card, bg=PRIMARY2)
        sub.pack(fill="x", pady=(6, 0))
        tk.Button(sub, text="试听", font=(FONT, 10), bg="#EDE7F6",
                  relief="flat", command=self.preview_sound).pack(side="left", fill="x", expand=True, padx=(0, 4), ipady=4)
        tk.Button(sub, text="静音", font=(FONT, 10), bg="#EDE7F6",
                  relief="flat", command=self.mute_sound).pack(side="left", fill="x", expand=True, padx=4, ipady=4)
        tk.Button(sub, text="恢复默认", font=(FONT, 10), bg="#EDE7F6",
                  relief="flat", command=self.reset_sound).pack(side="left", fill="x", expand=True, padx=(4, 0), ipady=4)

        self.btn_stop = self.big_btn(body, "■ 关闭铃声 / 停止提醒", RED, self.stop_ring)

        # 列表
        card2 = tk.Frame(body, bg=CARD, padx=14, pady=12)
        card2.pack(fill="both", expand=True, pady=(12, 0))
        tk.Label(card2, text="我的提醒", bg=CARD, fg=DEEP,
                 font=(FONT, 11, "bold")).pack(anchor="w")

        wrap = tk.Frame(card2, bg=CARD)
        wrap.pack(fill="both", expand=True, pady=(8, 0))
        self.listbox = tk.Listbox(wrap, font=(FONT, 11), activestyle="none",
                                  bg="#F7F8FC", fg=TXT, selectbackground=PRIMARY,
                                  selectforeground="white", relief="flat", height=8,
                                  highlightthickness=1, highlightbackground="#E6E9F2")
        bar = ttk.Scrollbar(wrap, command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=bar.set)
        self.listbox.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        self.listbox.bind("<<ListboxSelect>>", self.on_pick)

        row4 = tk.Frame(card2, bg=CARD)
        row4.pack(fill="x", pady=(10, 0))
        self.btn_del = self.big_btn(row4, "删除选中", "#FFFFFF", self.delete_selected,
                                    fg=SUB, outline=True)
        self.btn_del.pack(side="left", fill="x", expand=True, padx=(0, 4))
        self.big_btn(row4, "全部清空", "#FFFFFF", self.clear_all, fg=SUB,
                     outline=True).pack(side="left", fill="x", expand=True, padx=(4, 0))

        self.status = tk.Label(body, text="在列表里点一条选中，测试按钮才会亮。", bg=BG,
                               fg=SUB, font=(FONT, 9), anchor="w")
        self.status.pack(fill="x", pady=(10, 0))

        self.update_buttons()

    def big_btn(self, parent, text, bg, cmd, fg="white", outline=False):
        kw = dict(text=text, font=(FONT, 12, "bold"), relief="flat",
                  cursor="hand2", command=cmd)
        if outline:
            kw.update(bg="white", fg=fg, highlightthickness=1,
                      highlightbackground="#CFD4E3")
        else:
            kw.update(bg=bg, fg=fg, activebackground=bg, activeforeground=fg)
        b = tk.Button(parent, **kw)
        b.configure(pady=8)
        return b

    # ---------------- 铃声 ----------------
    def sound_text(self):
        p = self.cfg.get("sound", "")
        if p == "":
            return "当前铃声：系统提示音（默认）"
        if p is None:
            return "当前铃声：静音"
        return "当前铃声：" + os.path.basename(p)

    def pick_sound(self):
        p = filedialog.askopenfilename(title="选择铃声（wav 格式最稳）",
                                       filetypes=[("音频", "*.wav"), ("所有文件", "*.*")])
        if not p:
            return
        self.cfg["sound"] = p
        save_config(self.cfg)
        self.sound_label.configure(text=self.sound_text())
        self.set_status("铃声已设置：" + os.path.basename(p))

    def preview_sound(self):
        p = self.cfg.get("sound", "")
        if p is None:
            messagebox.showinfo(APP_NAME, "现在是静音模式，没有声音。")
            return
        if p == "":
            self.root.bell()
            return
        if not os.path.exists(p):
            messagebox.showwarning(APP_NAME, "找不到这个音频文件了，请重新选择。")
            return
        try:
            if winsound and p.lower().endswith(".wav"):
                winsound.PlaySound(p, winsound.SND_FILENAME | winsound.SND_ASYNC)
            else:
                self.root.bell()
        except Exception as e:
            messagebox.showwarning(APP_NAME, "试听失败：" + str(e))

    def mute_sound(self):
        self.cfg["sound"] = None
        save_config(self.cfg)
        self.sound_label.configure(text=self.sound_text())
        self.set_status("已静音，到点只弹提示。")

    def reset_sound(self):
        self.cfg["sound"] = ""
        save_config(self.cfg)
        self.sound_label.configure(text=self.sound_text())
        self.set_status("已恢复系统提示音。")

    def play_ring(self, text):
        self.ringing = True
        self.stop_bell_loop()
        p = self.cfg.get("sound", "")
        played = False
        if p is None:
            self.root.bell()
            played = True
        elif p and os.path.exists(p):
            try:
                if winsound and p.lower().endswith(".wav"):
                    winsound.PlaySound(p, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP)
                    played = True
                else:
                    self.root.bell()
                    played = True
            except Exception:
                played = False
        if not played:
            self.root.bell()
        # 非 wav 或非 Windows 用定时 bell 循环
        if winsound is None or not (p and p.lower().endswith(".wav")):
            self.bell_loop()

    def bell_loop(self):
        if not self.ringing:
            return
        try:
            self.root.bell()
        except Exception:
            pass
        self.bell_job = self.root.after(1000, self.bell_loop)

    def stop_bell_loop(self):
        if self.bell_job:
            try:
                self.root.after_cancel(self.bell_job)
            except Exception:
                pass
            self.bell_job = None

    def stop_ring(self):
        self.ringing = False
        self.stop_bell_loop()
        if winsound:
            try:
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass
        self.hide_alert()
        self.clear_banner()
        self.set_status("已关闭铃声。")

    # ---------------- 提醒 ----------------
    def set_soon(self):
        t = datetime.datetime.now() + datetime.timedelta(minutes=1)
        self.hour.set("%02d" % t.hour)
        self.minute.set("%02d" % t.minute)
        self.date_offset = 0
        self.date_var.set("今天")

    def toggle_tomorrow(self):
        self.date_offset = 0 if self.date_offset == 1 else 1
        self.date_var.set("明天" if self.date_offset == 1 else "今天")

    def build_when(self):
        try:
            h = int(float(self.hour.get())) % 24
            m = int(float(self.minute.get())) % 60
        except Exception:
            messagebox.showwarning(APP_NAME, "时间要填 0-23 的小时和 0-59 的分钟。")
            return None
        now = datetime.datetime.now()
        when = (now + datetime.timedelta(days=self.date_offset)).replace(
            hour=h, minute=m, second=0, microsecond=0)
        if self.date_offset == 0 and when <= now:
            when += datetime.timedelta(days=1)
        return when

    def add(self):
        text = self.entry.get().strip()
        if not text:
            messagebox.showwarning(APP_NAME, "先写一句提醒内容吧。")
            return
        when = self.build_when()
        if when is None:
            return
        self.reminders.append(Reminder(when, text))
        self.reminders.sort(key=lambda r: r.when)
        self.persist()
        self.entry.delete(0, "end")
        self.refresh_list()
        self.set_status("已添加第 %d 条，点它选中后可以测试。" % len(self.reminders))

    def persist(self):
        self.cfg["reminders"] = [r.to_dict() for r in self.reminders]
        save_config(self.cfg)

    def on_pick(self, _evt=None):
        sel = self.listbox.curselection()
        self.selected = sel[0] if sel else None
        self.update_buttons()
        if self.selected is not None and self.selected < len(self.reminders):
            r = self.reminders[self.selected]
            self.set_status("已选中第 %d 条：%s" % (self.selected + 1, r.text))

    def update_buttons(self):
        ok = self.selected is not None
        for b in (self.btn_test, self.btn_del):
            b.configure(state="normal" if ok else "disabled",
                        bg=(ACCENT if b is self.btn_test else "white") if ok else "#E0E0E0",
                        fg="white" if (ok and b is self.btn_test) else SUB)

    def refresh_list(self):
        self.listbox.delete(0, "end")
        for i, r in enumerate(self.reminders):
            self.listbox.insert("end", "第 %d 条   %s   %s" % (
                i + 1, r.when.strftime("%m-%d %H:%M"), r.text))
        if self.reminders:
            self.selected = None
        self.update_buttons()

    def start_test(self):
        if not self.reminders:
            messagebox.showinfo(APP_NAME, "先添加一条提醒。")
            return
        idx = self.selected
        if idx is None or idx >= len(self.reminders):
            messagebox.showinfo(APP_NAME, "先在列表里点选一条提醒。")
            return
        r = self.reminders[idx]
        self.test_target = r.text
        self.test_fire_at = time.time() + 10
        self.set_banner_countdown(r.text)

    def delete_selected(self):
        if self.selected is None or self.selected >= len(self.reminders):
            messagebox.showinfo(APP_NAME, "先在列表里点选一条提醒。")
            return
        i = self.selected
        self.reminders.pop(i)
        self.selected = None
        self.persist()
        self.refresh_list()
        self.set_status("已删除第 %d 条。" % (i + 1))

    def clear_all(self):
        if not self.reminders:
            return
        if not messagebox.askyesno(APP_NAME, "清空全部 %d 条提醒？" % len(self.reminders)):
            return
        self.reminders = []
        self.selected = None
        self.persist()
        self.refresh_list()
        self.set_status("已清空全部提醒。")

    # ---------------- 定时循环 ----------------
    def tick(self):
        now = datetime.datetime.now()
        # 到点检查
        due = [r for r in self.reminders if r.when <= now]
        if due and not self.ringing:
            r = due[0]
            self.reminders.remove(r)
            self.persist()
            self.refresh_list()
            self.fire(r.text)

        # 测试倒计时
        if self.test_fire_at and not self.ringing:
            left = self.test_fire_at - time.time()
            if left > 0:
                self.set_banner_countdown(self.test_target, left)
            else:
                self.test_fire_at = 0
                self.fire(self.test_target)

        self.root.after(500, self.tick)

    def fire(self, text):
        self.play_ring(text)
        self.show_alert(text)

    # ---------------- 提示条 ----------------
    def set_banner_countdown(self, text, left=None):
        if left is None:
            left = max(0, self.test_fire_at - time.time())
        self.banner.configure(text="⏳ 还有 %d 秒　测试：%s" % (int(left + 0.999), text))
        self.banner.pack(fill="x", pady=(0, 10), before=self.card1)
        self.btn_stop.pack(fill="x", pady=(10, 0))

    def clear_banner(self):
        self.banner.pack_forget()
        self.btn_stop.pack_forget()

    # ---------------- 全屏弹窗 ----------------
    def show_alert(self, text):
        self.hide_alert()
        top = tk.Toplevel(self.root)
        top.attributes("-topmost", True)
        try:
            top.attributes("-fullscreen", True)
        except Exception:
            top.geometry("1000x700")
        top.configure(bg="#0B1020")
        top.overrideredirect(False)
        top.title("时间到了")

        holder = tk.Frame(top, bg="#0B1020")
        holder.place(relx=0.5, rely=0.5, anchor="center")

        card = tk.Frame(holder, bg="white", padx=36, pady=28)
        card.pack()

        tk.Label(card, text="🔔", bg="white", font=(FONT, 40)).pack()
        tk.Label(card, text="时间到了", bg="white", fg="#E65100",
                 font=(FONT, 18, "bold")).pack(pady=(6, 14))
        tk.Label(card, text=text or "（没有写内容）", bg="white", fg=TXT,
                 font=(FONT, 16), wraplength=520,
                 justify="center").pack(pady=(0, 6))
        tk.Label(card, text="现在 " + datetime.datetime.now().strftime("%H:%M"),
                 bg="white", fg=SUB, font=(FONT, 9)).pack(pady=(0, 18))

        tk.Button(card, text="■ 关闭铃声", font=(FONT, 13, "bold"),
                  bg=RED, fg="white", relief="flat", cursor="hand2",
                  command=self.stop_ring).pack(fill="x", ipady=8)
        tk.Button(card, text="知道了", font=(FONT, 11),
                  bg="white", fg=SUB, relief="flat", cursor="hand2",
                  highlightthickness=1, highlightbackground="#CFD4E3",
                  command=self.hide_alert).pack(fill="x", pady=(10, 0), ipady=6)

        top.bind("<Escape>", lambda e: self.hide_alert())
        self.alert = top
        try:
            top.lift()
            top.focus_force()
        except Exception:
            pass

    def hide_alert(self):
        if self.alert is not None:
            try:
                self.alert.destroy()
            except Exception:
                pass
            self.alert = None

    # ---------------- 其他 ----------------
    def set_status(self, msg):
        self.status.configure(text=msg)

    def on_close(self):
        self.persist()
        self.stop_bell_loop()
        if winsound:
            try:
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass
        self.root.destroy()


def main():
    root = tk.Tk()
    try:
        root.tk.call("tk", "scaling", 1.25)
    except Exception:
        pass
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
