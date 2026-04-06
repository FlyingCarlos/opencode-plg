#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import base64
import re
from pathlib import Path

import mammoth

try:
    import markdownify as md_lib
    HAS_MARKDOWNIFY = True
except ImportError:
    HAS_MARKDOWNIFY = False

try:
    from bs4 import BeautifulSoup
    HAS_BS4 = True
except ImportError:
    HAS_BS4 = False

STYLE_MAP = """
p[style-name='Title'] => h1:fresh
p[style-name='Subtitle'] => p.subtitle
p[style-name='Caption'] => p
"""

EXT_MAP = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/gif": ".gif",
    "image/bmp": ".bmp",
    "image/tiff": ".tif",
    "image/webp": ".webp",
    "image/svg+xml": ".svg",
    "image/x-emf": ".emf",
    "image/x-wmf": ".wmf",
}


def slugify(name: str) -> str:
    name = name.strip().lower()
    name = re.sub(r"[^\w一-鿿\-\.]+", "-", name)
    name = re.sub(r"-{2,}", "-", name).strip("-")
    return name or "document"


def unique_image_name(index: int, content_type: str) -> str:
    ext = EXT_MAP.get(content_type, "." + content_type.split("/")[-1].replace("+xml", ""))
    return f"image_{index:03d}{ext}"


def build_converter(images_dir_abs: Path, images_dir_rel: str):
    counter = {"n": 0}

    def convert_image(image):
        counter["n"] += 1
        filename = unique_image_name(counter["n"], image.content_type)
        with image.open() as image_bytes:
            (images_dir_abs / filename).write_bytes(image_bytes.read())
        return {"src": f"{images_dir_rel}/{filename}".replace("\\", "/")}

    return convert_image


def build_converter_embedded():
    """Build a converter that embeds images as base64 data URIs."""
    counter = {"n": 0}

    def convert_image(image):
        counter["n"] += 1
        with image.open() as image_bytes:
            image_data = image_bytes.read()
        b64_data = base64.b64encode(image_data).decode("utf-8")
        data_uri = f"data:{image.content_type};base64,{b64_data}"
        return {"src": data_uri}

    return convert_image


def fix_table_headers(html: str) -> str:
    """将每个表格第一行的 <td> 替换为 <th>，使 markdownify 正确生成表头行。"""
    if HAS_BS4:
        soup = BeautifulSoup(html, "html.parser")
        for table in soup.find_all("table"):
            first_row = table.find("tr")
            if first_row:
                for td in first_row.find_all("td"):
                    td.name = "th"
        return str(soup)
    else:
        # 降级方案：正则替换，只处理第一个 <tr>...</tr>
        def replace_first_tr(m):
            inner = re.sub(r"<td([\s>])", r"<th", m.group(1))
            inner = re.sub(r"</td>", "</th>", inner)
            return f"<tr>{inner}</tr>"

        # 对每个 <table> 单独处理
        def fix_table(tm):
            table_html = tm.group(0)
            # 只替换表格内第一个 <tr>
            fixed, n = re.subn(
                r"<tr>(.*?)</tr>",
                replace_first_tr,
                table_html,
                count=1,
                flags=re.DOTALL,
            )
            return fixed

        return re.sub(r"<table[\s\S]*?</table>", fix_table, html, flags=re.DOTALL)


def html_to_markdown(html: str) -> str:
    html = fix_table_headers(html)
    return md_lib.markdownify(
        html,
        heading_style="ATX",
        bullets="-",
        strip=["script", "style"],
    )


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Convert DOCX to Markdown.\n"
            "Default pipeline: DOCX -> HTML (mammoth) -> Markdown (markdownify).\n"
            "Tables, images, and headings are fully preserved.\n"
            "Requires: pip install mammoth markdownify beautifulsoup4"
        )
    )
    parser.add_argument("input_docx", help="Path to input .docx file")
    parser.add_argument(
        "-o", "--output-dir",
        default="output",
        help="Directory for output Markdown and images (default: output)",
    )
    parser.add_argument(
        "--images-dir",
        default="images",
        help="Relative image directory name inside output-dir (default: images)",
    )
    parser.add_argument(
        "--output-name",
        default=None,
        help="Output markdown filename without extension (default: derived from input filename)",
    )
    parser.add_argument(
        "--no-markdownify",
        action="store_true",
        help="Use mammoth native markdown output instead (tables may be lost)",
    )
    parser.add_argument(
        "--embed-images",
        action="store_true",
        help="Embed images as base64 data URIs in the Markdown (creates a self-contained document)",
    )

    args = parser.parse_args()

    use_markdownify = (not args.no_markdownify) and HAS_MARKDOWNIFY

    if not args.no_markdownify and not HAS_MARKDOWNIFY:
        print(
            "[warning] markdownify not installed. Falling back to mammoth native markdown.\n"
            "          Install with: pip install markdownify beautifulsoup4\n"
        )
    if use_markdownify and not HAS_BS4:
        print(
            "[warning] beautifulsoup4 not installed. Table headers may not render correctly.\n"
            "          Install with: pip install beautifulsoup4\n"
        )

    input_path = Path(args.input_docx).resolve()
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")
    if input_path.suffix.lower() != ".docx":
        raise ValueError("Input file must be a .docx file")

    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    output_stem = slugify(args.output_name) if args.output_name else slugify(input_path.stem)
    md_path = output_dir / f"{output_stem}.md"

    if args.embed_images:
        image_converter = build_converter_embedded()
    else:
        images_dir_rel = args.images_dir.strip("/\\")
        images_dir_abs = output_dir / images_dir_rel
        images_dir_abs.mkdir(parents=True, exist_ok=True)
        image_converter = build_converter(images_dir_abs, images_dir_rel)

    with open(input_path, "rb") as docx_file:
        if use_markdownify:
            result = mammoth.convert_to_html(
                docx_file,
                convert_image=mammoth.images.img_element(image_converter),
                style_map=STYLE_MAP,
            )
            markdown = html_to_markdown(result.value)
        else:
            result = mammoth.convert_to_markdown(
                docx_file,
                convert_image=mammoth.images.img_element(image_converter),
                style_map=STYLE_MAP,
            )
            markdown = result.value

    md_path.write_text(markdown, encoding="utf-8")

    mode = "html → markdownify" if use_markdownify else "mammoth native markdown"
    print(f"Mode:                {mode}")
    print(f"Markdown written to: {md_path}")
    if args.embed_images:
        print(f"Images:              embedded as base64 (self-contained)")
    else:
        print(f"Images written to:   {images_dir_abs}")

    if result.messages:
        print("\nWarnings:")
        for msg in result.messages:
            print(f"  - {msg.type}: {msg.message}")


if __name__ == "__main__":
    main()
