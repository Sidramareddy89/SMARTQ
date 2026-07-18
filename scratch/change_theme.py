import re

file_path = r"c:\Users\pooja\OneDrive\Desktop\4-PBL-PROJECT\freeto use 3 - Copy\floral\USSR.html\uoiftlexia_comms.html"

with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Replace body background
content = re.sub(r'background: linear-gradient\(145deg, #eedbbe 0%, #ecbc7c 50%, #f2ba60 100%\);', r'background: #f4f7f6;', content)
# Text color
content = content.replace('color: #3a2c1f;', 'color: #1e293b;')
# Orange/browns to blues
content = content.replace('#d4923a', '#2563eb')
content = content.replace('#c47a2a', '#1d4ed8')
content = content.replace('#c47a2e', '#1d4ed8')
content = content.replace('#b8622a', '#1e40af')
content = content.replace('#a05a1a', '#1e3a8a')
content = content.replace('#b89a70', '#64748b') # cancel buttons
content = content.replace('#8b6946', '#475569') # subtle text
content = content.replace('#a88866', '#64748b') # placeholder
content = content.replace('#5a3e2a', '#0f172a') # titles
content = content.replace('#e6b87e', '#93c5fd') # borders light
content = content.replace('#e2d4c0', '#e2e8f0') # inputs
content = content.replace('rgba(210, 180, 140, 0.4)', 'rgba(148, 163, 184, 0.2)')
content = content.replace('rgba(210, 180, 140, 0.5)', 'rgba(148, 163, 184, 0.3)')
content = content.replace('rgba(196, 122, 42', 'rgba(37, 99, 235')
content = content.replace('#fffef9', '#ffffff')
content = content.replace('#fffef7', '#ffffff')
content = content.replace('#fff5e6', '#eff6ff')

# Replace Header HTML to add Home button
header_original = """<div class="customer-header">
  <div class="logo">
    <h1><i class="fas fa-clock"></i> Smart Queue | Customer Portal</h1>
  </div>
  <button class="account-btn" onclick="showAccountModal()">
    <i class="fas fa-user-circle"></i> My Account
  </button>
</div>"""

header_new = """<div class="customer-header">
  <div class="logo">
    <h1><i class="fas fa-clock"></i> Smart Queue | Customer Portal</h1>
  </div>
  <div style="display: flex; gap: 1rem; align-items: center;">
    <button class="account-btn" onclick="window.location.href='/udvb.html'" style="background: transparent; color: #2563eb; border: 2px solid #2563eb;">
      <i class="fas fa-home"></i> Home
    </button>
    <button class="account-btn" onclick="showAccountModal()">
      <i class="fas fa-user-circle"></i> My Account
    </button>
  </div>
</div>"""

content = content.replace(header_original, header_new)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print("Theme changed successfully.")
