#!/usr/bin/env python3
"""Synchronize package availability matrices and download tables from pgext into content/download.{md,zh.md}."""

from __future__ import annotations

import argparse
import os
import re
from pathlib import Path

EXTENSIONS = ("acdat", "pgs3", "opencc")


def absolute_catalog_links(text: str) -> str:
    return re.sub(r"\]\(/(?!/)", "](https://pgext.cloud/", text)


def table_reader_attributes(match: re.Match[str]) -> str:
    """Preserve source table attributes and add missing reader opt-ins."""
    attributes = match.group(1)
    classes = set(re.findall(r"(?:^|\s)\.([\w-]+)", attributes))
    missing = [name for name in ("wide", "expand") if name not in classes]
    return "{" + attributes.rstrip() + "".join(" ." + name for name in missing) + "}"


def parse_pgext_markdown(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")

    matrix_match = re.search(
        r"(\| \*\*Linux\*\* / \*\*PG\*\* \|.*?\n\{\.matrix(?:\s+[^{}\n]*)?\})",
        text,
        re.S,
    )
    if not matrix_match:
        raise ValueError(f"Could not find {{.matrix}} table in {path}")
    matrix_en = re.sub(r"\{(\.matrix\b[^{}\n]*)\}", table_reader_attributes, matrix_match.group(1))
    matrix_en = absolute_catalog_links(matrix_en)
    matrix_zh = matrix_en.replace(
        "| **Linux** / **PG** |", "| **系统平台 / PG 版本** |", 1
    )

    packages_match = re.search(
        r'(\{\{< tabs group="pgmajor" >\}\}.*?\{\{< /tabs >\}\})',
        text,
        re.S,
    )
    if not packages_match:
        raise ValueError(f"Could not find pgmajor tabs in {path}")

    packages_en = packages_match.group(1)

    # Replace internal pgext /os/<target> links with our {{< os "<target>" >}} shortcode
    packages_en = re.sub(
        r"\[([a-z0-9_.-]+)\]\(/os/\1\)",
        r'{{< os "\1" >}}',
        packages_en,
    )
    packages_en = re.sub(r"\{(\.downloads\b[^{}\n]*)\}", table_reader_attributes, packages_en)

    packages_en = absolute_catalog_links(packages_en)
    packages_zh = re.sub(
        r"\| \*\*Package\*\* \| \*\*Version\*\* \| \*\*OS\*\* \| \*\*ORG\*\* \| \*\*SIZE\*\* \| \*\*File URL\*\* \|",
        "| **软件包名称** | **版本** | **系统与架构** | **软件源** | **体积** | **软件包下载直链** |",
        packages_en,
        flags=re.I,
    )

    return {
        "matrix_en": matrix_en,
        "matrix_zh": matrix_zh,
        "packages_en": packages_en,
        "packages_zh": packages_zh,
    }


def build_page(data: dict[str, dict[str, str]], language: str) -> str:
    zh = language == "zh"
    prefix = "/zh" if zh else ""
    title = "软件包下载" if zh else "Package downloads"
    description = (
        "按 PostgreSQL 主版本、Linux 发行版和 CPU 架构查找 RPM 与 DEB。"
        if zh else "Find RPM and DEB packages by PostgreSQL major, distribution and architecture."
    )
    sections = [
        f"---\ntitle: {title}\ndescription: {description}\nweight: 20\ntype: docs\n"
        "page_width: wide\nsidebar_enabled: false\nbody_class: td-download-page\n---",
        description,
        "## " + ("安装" if zh else "Install") + " {#install}",
        "```bash\npig repo add pgsql -u\npig ext add acdat pgs3 opencc\n```",
        ("按需选择扩展。表中的 N/A 表示该组合没有软件包。"
         if zh else "Select the extensions you use. N/A marks a combination without a package."),
    ]
    for slug in EXTENSIONS:
        guide = "getting-started" if slug == "acdat" else "installation"
        label = "安装指南" if zh else "Installation guide"
        catalog = "扩展目录" if zh else "Package catalog"
        files = "软件包文件" if zh else "Package files"
        sections.extend([
            f"## {slug} {{#{slug}}}",
            f"[{label}]({prefix}/docs/{slug}/{guide}/) · [{catalog}](https://pgext.cloud/e/{slug}/)",
            data[slug][f"matrix_{language}"],
            f"### {files} {{#{slug}-packages}}",
            data[slug][f"packages_{language}"],
        ])
    return "\n\n".join(sections) + "\n"


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    site = Path(os.environ.get("PGEXT_SITE_DIR") or Path.home() / "build" / "pgext.cloud").expanduser()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pgext-dir",
        type=Path,
        default=site / "content" / "e",
        help="Extension page directory (default: content/e under PGEXT_SITE_DIR or ~/build/pgext.cloud)",
    )
    args = parser.parse_args()

    data: dict[str, dict[str, str]] = {}
    for ext in EXTENSIONS:
        md_path = args.pgext_dir / f"{ext}.md"
        if not md_path.is_file():
            raise FileNotFoundError(f"Missing pgext source file: {md_path}")
        data[ext] = parse_pgext_markdown(md_path)

    en_out = root / "content" / "download.md"
    zh_out = root / "content" / "download.zh.md"
    en_out.write_text(build_page(data, "en"), encoding="utf-8")
    zh_out.write_text(build_page(data, "zh"), encoding="utf-8")
    print(f"Synced {en_out} and {zh_out} from {args.pgext_dir}")


if __name__ == "__main__":
    main()
