# Scripts Guide for Agents

This directory currently contains one script that agents may call: `docx_to_md.py`.

## What It Does

Use this script to convert a `.docx` file into Markdown and export embedded images.

## How To Run

Always run it from the repository root with `uv run`.

Basic usage:

```bash
uv run scripts/docx_to_md.py <input.docx>
```

Example:

```bash
uv run scripts/docx_to_md.py ./example.docx
```

## Arguments

Required:

- `input_docx`: path to the source `.docx` file

Optional:

- `-o, --output-dir`: output directory for generated Markdown and images, default `output`
- `--images-dir`: image subdirectory inside `output-dir`, default `images`
- `--embed-images`: embed images as base64 data URIs in the Markdown file; creates a self-contained document

Examples:

```bash
uv run scripts/docx_to_md.py ./input/report.docx -o ./output --images-dir assets
```

```bash
uv run scripts/docx_to_md.py ./input/report.docx --embed-images
```

## Output

**Default mode (without `--embed-images`):**
- Markdown file is written to `<output-dir>/` with a name derived from the input filename
- Images are written to `<output-dir>/<images-dir>/`
- Image links in the Markdown use relative paths

**Self-contained mode (with `--embed-images`):**
- Markdown file is written to `<output-dir>/` with a name derived from the input filename
- No external image directory is created
- Images are embedded as base64 data URIs within the Markdown file
- The generated Markdown is fully self-contained and portable

## Agent Notes

- Use repository-root relative paths when possible
- Use `--embed-images` for self-contained documents that don't require external image files
- Use the default mode if external image files are needed or preferred
- Assume the script will create the output directory if needed
- When using `--embed-images`, only the Markdown file is generated (no images directory)
- When not using `--embed-images`, check both the generated Markdown file and the extracted images directory
- Note that embedded images increase the Markdown file size, but make it portable without dependencies

## Common Commands

Convert a file with defaults:

```bash
uv run scripts/docx_to_md.py ./input.docx
```

Convert to a specific output directory:

```bash
uv run scripts/docx_to_md.py ./input.docx -o ./output
```

Convert with a custom image directory:

```bash
uv run scripts/docx_to_md.py ./input.docx --images-dir assets
```

Convert to a self-contained Markdown file with embedded images:

```bash
uv run scripts/docx_to_md.py ./input.docx --embed-images
```
