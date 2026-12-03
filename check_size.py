import os

def check_size():
    with open('tiny-checkers-01-run-20261201', 'rb') as f:
        content = f.read()
        size = len(content)
        if size > 4096:
            print(f"Error: File size exceeds 4096 bytes ({size} bytes)")
            exit(1)
        print(f"File size: {size} bytes")

if __name__ == '__main__':
    check_size()
