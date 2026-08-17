import os
import re

# Emojis to strip from CLI logs, badges, and automation prints
target_emojis = [
    "🟢", "🟡", "🔴", "🚀", "🧠", "✅", "❌", "⚠️", "🎉", "🔥", "✨", 
    "🛠️", "🛠", "📌", "📄", "📈", "📊", "🎯", "🛑"
]

files_to_clean = [
    "src/dashboard/app.py",
    "src/analytics/clustering.py",
    "fix_missing.py",
    "generate_final_docs.py",
    "verify_sprint6.py"
]

pattern = re.compile("|".join(re.escape(e) for e in target_emojis))

for file_path in files_to_clean:
    if os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()

        cleaned_content = pattern.sub("", content)

        # Standardize badges and CLI text cleanly
        cleaned_content = cleaned_content.replace("[PASS]", "[PASS]").replace("VERIFIED", "VERIFIED")
        
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(cleaned_content)
        print(f"[CLEANED] Removed emojis from {file_path}")

print("\nEmoji cleanup completed across scripts, CLI logs, and KPI badges.")
