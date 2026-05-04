import os
import json
import shutil
from flask import Flask, render_template
from config import Config

def build():
    # Setup Flask app for rendering
    app = Flask(__name__, template_folder='templates', static_folder='static')
    app.config.from_object(Config)

    # Load languages
    with open(Config.TRANSLATIONS_FILE, 'r', encoding='utf-8') as f:
        languages = json.load(f)

    # Create docs directory (for GitHub Pages)
    output_dir = os.path.join(Config.BASE_DIR, 'docs')
    if os.path.exists(output_dir):
        shutil.rmtree(output_dir)
    os.makedirs(output_dir)

    # Mock Instagram data for static build
    ig_data = {
        "full_name": "Toprak Şen",
        "username": "tortor1834",
        "profile_pic": "static/images/IMG_0251_instagram.webp"
    }

    # Render each language
    with app.app_context():
        for lang_code, lang_data in languages.items():
            # Calculate relative path to root
            rel_root = "" if lang_code == 'en' else "../"
            
            rendered = render_template('index.html', 
                                       lang=lang_data, 
                                       lang_code=lang_code, 
                                       all_langs=languages,
                                       ig=ig_data,
                                       rel_root=rel_root)
            
            # GitHub Pages doesn't support the dynamic lang routing we had, 
            # so we'll fix the internal links in the rendered HTML to be relative
            rendered = rendered.replace('href="/?lang=', f'href="{rel_root}')
            rendered = rendered.replace('src="/static/', f'src="{rel_root}static/')
            rendered = rendered.replace('content="/static/', f'content="{rel_root}static/')
            rendered = rendered.replace('href="/static/', f'href="{rel_root}static/')
            
            if lang_code == 'en': # Default language at root
                output_path = os.path.join(output_dir, 'index.html')
            else:
                lang_dir = os.path.join(output_dir, lang_code)
                os.makedirs(lang_dir, exist_ok=True)
                output_path = os.path.join(lang_dir, 'index.html')
            
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(rendered)
            print(f"Rendered {lang_code} to {output_path}")

    # Copy static files
    static_src = os.path.join(Config.BASE_DIR, 'static')
    static_dst = os.path.join(output_dir, 'static')
    shutil.copytree(static_src, static_dst)
    
    # Generate responsive image sizes if Pillow is available
    try:
        from PIL import Image
        img_dir = os.path.join(static_dst, 'images')
        for filename in os.listdir(img_dir):
            if filename.endswith('.webp'):
                path = os.path.join(img_dir, filename)
                with Image.open(path) as img:
                    orig_width, orig_height = img.size
                    for size in [320, 640, 1024, 1920]:
                        if size < orig_width:
                            new_height = int((size / orig_width) * orig_height)
                            resized = img.resize((size, new_height), Image.Resampling.LANCZOS)
                            resized.save(path.replace('.webp', f'-{size}w.webp'), 'WEBP', quality=80)
        print("Generated responsive image sizes.")
    except Exception as e:
        print(f"Responsive image generation failed: {e}")

    # Generate Sitemap
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for lang_code in languages.keys():
        loc = f"https://sent99027-a11y.github.io/Aethel/{'' if lang_code == 'en' else lang_code + '/'}"
        sitemap.append(f"  <url><loc>{loc}</loc><priority>{'1.0' if lang_code == 'en' else '0.8'}</priority></url>")
    sitemap.append('</urlset>')
    with open(os.path.join(output_dir, 'sitemap.xml'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(sitemap))
    print("Generated sitemap.xml")

    # Create 404.html (Copy of English index)
    shutil.copy(os.path.join(output_dir, 'index.html'), os.path.join(output_dir, '404.html'))
    print("Created 404.html")

    # Create .nojekyll
    with open(os.path.join(output_dir, '.nojekyll'), 'w') as f:
        f.write('')
    print("Created .nojekyll")

    # Create robots.txt
    with open(os.path.join(output_dir, 'robots.txt'), 'w') as f:
        f.write("User-agent: *\nAllow: /\nSitemap: https://sent99027-a11y.github.io/Aethel/sitemap.xml")

    # Create netlify.toml (Keep it just in case, but update for docs)
    with open(os.path.join(Config.BASE_DIR, 'netlify.toml'), 'w') as f:
        f.write("""
[build]
  publish = "docs"
  command = "python build.py"

[functions]
  directory = "functions"

[[redirects]]
  from = "/api/*"
  to = "/.netlify/functions/api/:splat"
  status = 200
""")
    print("Updated netlify.toml")

if __name__ == "__main__":
    build()
