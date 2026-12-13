"""Render a daily text alert as a standalone, offline HTML preview."""
from html import escape
from pathlib import Path
import sys


def render(folder):
    message = (folder / "alert.txt").read_text(encoding="utf-8").strip()
    when, _, body = message.partition(" | ")
    markup = """<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Daily pickup review</title>
<style>
* {box-sizing:border-box}
body {margin:0;background:white;color:#122941;font-family:Arial,sans-serif}
main {border:1px solid #badbd3;border-left:7px solid #12685f;
      background:#eef8f5;border-radius:10px;padding:19px 23px 20px;max-width:820px}
header {color:#12685f;font-size:16px;display:flex;flex-wrap:wrap;
        justify-content:space-between;align-items:center;gap:7px}
b {letter-spacing:.08em;font-size:15px}
p {font-size:21px;line-height:1.43;text-wrap:balance;max-width:65ch;margin:10px 0 0}
</style>
<main><header><b>DAILY PICKUP REVIEW</b><span>%s</span></header><p>%s</p></main></html>
""" % (escape(when), escape(body).replace('due by tomorrow. ', 'due by tomorrow.<br>'))
    (folder / "preview.html").write_text(markup, encoding="utf-8")


if __name__ == "__main__":
    render(Path(sys.argv[1] if len(sys.argv) > 1 else "output"))
