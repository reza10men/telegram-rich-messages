import os
import zipfile

def zip_folder(folder_path, output_zip, prefix=""):
    if os.path.exists(output_zip):
        os.remove(output_zip)
    with zipfile.ZipFile(output_zip, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(folder_path):
            if '__pycache__' in root:
                continue
            for f in files:
                if f.endswith('.pyc') or f.endswith('.pyo'):
                    continue
                file_path = os.path.join(root, f)
                rel_path = os.path.relpath(file_path, folder_path).replace('\\', '/')
                arcname = f"{prefix}/{rel_path}" if prefix else rel_path
                zf.write(file_path, arcname)
    print(f"[OK] Created {output_zip} ({os.path.getsize(output_zip)} bytes)")

def package_all():
    print("Packaging Telegram Skills into dist/...")
    dist_dir = 'dist'
    os.makedirs(dist_dir, exist_ok=True)

    # 1. Package telegram-rich-messages
    rich_dir = os.path.join('skills', 'telegram-rich-messages')
    if os.path.exists(rich_dir):
        zip_folder(rich_dir, os.path.join(dist_dir, 'telegram-rich-messages-skill.zip'), 'telegram-rich-messages')

    # 2. Package telegram-serverless
    serverless_dir = os.path.join('skills', 'telegram-serverless')
    if os.path.exists(serverless_dir):
        zip_folder(serverless_dir, os.path.join(dist_dir, 'telegram-serverless-skill.zip'), 'telegram-serverless')

    print("SUCCESS: All skill archives built in dist/!")

if __name__ == '__main__':
    package_all()
