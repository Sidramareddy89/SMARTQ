import os

def main():
    path = 'floral/USSR.html/uoiftlexia_comms.html'
    if not os.path.exists(path):
        print("Error: file not found")
        return
        
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()
        
    # Replace the udvb.html link
    content = content.replace("window.location.href='/udvb.html'", "window.location.href='/index.html'")
    content = content.replace("window.location.href = '/udvb.html'", "window.location.href = '/index.html'")
    
    # Replace phonex.html redirects
    content = content.replace("/phonex.html", "/login.html?role=customer")
    content = content.replace("phonex.html", "login.html?role=customer")
    
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)
        
    print("Successfully replaced links!")

if __name__ == '__main__':
    main()
