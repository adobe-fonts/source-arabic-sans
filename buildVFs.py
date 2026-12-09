#!/usr/bin/env python3
# Copyright 2024 Adobe
# All Rights Reserved.
#
# NOTICE: Adobe permits use, modification, and distribution under the
# Adobe license agreement that accompanies this file.

"""Build the upright CFF2 and TrueType variable fonts from pre-generated FEA."""

import argparse
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

from defcon import Font
from fontTools.designspaceLib import DesignSpaceDocument
from fontTools.ttLib import TTFont

FAMILY_NAME = "SourceArabicSansVF"
ROOT_DIR = Path(__file__).resolve().parent
TABLES_FROM_OTF = (
    "BASE", "cmap", "GDEF", "GPOS", "GSUB", "MVAR", "OS/2",
    "STAT", "hhea", "DSIG", "name", "post", "fvar",
)


def get_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-v", "--verbose", action="store_true")
    parser.add_argument("--hinted", action="store_true", help="hint the CFF2 VF")
    parser.add_argument(
        "-d", "--debug", action="store_true", help="keep the isolated build directory")
    return parser.parse_args()


def run_cmd(cmd_list, cwd, verbose=False):
    """Stop on failure and retain the failing command's diagnostics."""
    command = [str(item) for item in cmd_list]
    print(f"+ {shlex.join(command)}", flush=True)
    if verbose:
        subprocess.run(command, cwd=cwd, check=True)
    else:
        result = subprocess.run(
            command, cwd=cwd, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True)
        if result.returncode:
            print(result.stdout, file=sys.stderr, end="")
            raise subprocess.CalledProcessError(result.returncode, command)


def build_sfntedit_args(font_path, table_names, work_dir):
    """Use only tables that exist in the source font."""
    with TTFont(font_path) as font:
        return ",".join(
            f"{tag}={work_dir / ('table_' + tag.replace('/', ''))}"
            for tag in table_names if tag in font
        )


def prepare_ttf_sources(designspace, goadb_path, layout_font):
    """Apply the compiled cmap and GOADB names to the copied TrueType inputs."""
    from afdko.makeotf import getGOADBData

    entries = getGOADBData(goadb_path)
    order = [source for final, source, unicode_value in entries]
    names = {source: final for final, source, unicode_value in entries}
    sources = {final: source for source, final in names.items()}
    unicodes = {}
    with TTFont(layout_font) as compiled:
        cmap = compiled.getBestCmap()
        if cmap is None:
            raise ValueError(f"No Unicode cmap in {layout_font}")
        for codepoint, final in cmap.items():
            unicodes.setdefault(sources[final], []).append(codepoint)
    excluded = set()
    for source in designspace.sources:
        font = Font(source.path)
        lib = font.lib
        glyphs = set(font.keys())
        lib["public.glyphOrder"] = [name for name in order if name in glyphs]
        lib["public.postscriptNames"] = names
        lib["public.skipExportGlyphs"] = sorted(glyphs.difference(order))
        excluded.update(lib["public.skipExportGlyphs"])
        for glyph in font:
            glyph.unicodes = unicodes.get(glyph.name, [])
        font.save()
    designspace.lib["public.skipExportGlyphs"] = sorted(excluded)
    designspace.write(designspace.path)


def build_vf(args, work_dir):
    # Copy only build inputs, including pre-generated Upright/*.fea files.
    for path in ROOT_DIR.glob("*.fea"):
        shutil.copy2(path, work_dir / path.name)
    for name in ("GlyphOrderAndAliasDB", "FontMenuNameDB"):
        shutil.copy2(ROOT_DIR / name, work_dir / name)
    shutil.copytree(
        ROOT_DIR / "Upright", work_dir / "Upright",
        ignore=shutil.ignore_patterns(
            "Instances", "SourceSans_*.ufo", "*.otf", "*.ttf", ".DS_Store"))

    designspace_file = work_dir / "Upright" / f"{FAMILY_NAME}.designspace"
    designspace = DesignSpaceDocument.fromfile(designspace_file)
    for source in designspace.sources:
        source_path = Path(source.path).resolve()
        if not source_path.is_relative_to(work_dir) or not source_path.is_dir():
            raise ValueError(f"Master is missing or outside the build copy: {source_path}")
    feature_file = work_dir / "featuresVF.fea"
    output_otf = work_dir / f"{FAMILY_NAME}-Upright.otf"
    temp_otf = work_dir / f"{FAMILY_NAME}-Upright.totf"
    output_ttf = work_dir / f"{FAMILY_NAME}-Upright.ttf"
    verbose = args.verbose or args.debug

    def run(command):
        run_cmd(command, work_dir, verbose)

    if args.hinted:
        hinting_data = work_dir / "Upright" / "vf_hinting_metadata.plist"
        if not hinting_data.is_file():
            raise FileNotFoundError(f"Missing CFF2 hinting metadata: {hinting_data}")

    run(["buildmasterotfs", "--mkot", "-gs,-osv,4", "-d", designspace_file])
    if args.hinted:
        run([sys.executable, "-m", "afdko.otfautohint.splitpsdicts",
             "-m", hinting_data, "-d", designspace_file])
    run(["buildcff2vf", "-k", "--omit-mac-names",
         "-d", designspace_file, "-o", temp_otf])
    run(["afdko", "addfeatures", "-omitMacNames", "-osv", "4",
         "-lic", "ADOBE", "-f", temp_otf, "-ff", feature_file,
         "-ds", designspace_file, "-gf", work_dir / "GlyphOrderAndAliasDB",
         "-o", output_otf])
    if args.hinted:
        run(["otfautohint", "--no-flex", output_otf])

    cff2_file = work_dir / "table_CFF2"
    run(["tx", "-cff2", "+S", "+b", "-std", output_otf, cff2_file])
    run(["sfntedit", "-a", f"CFF2={cff2_file}", output_otf])
    prepare_ttf_sources(designspace, work_dir / "GlyphOrderAndAliasDB", output_otf)
    run(["fontmake", "-m", designspace_file, "-o", "variable",
         "--production-names", "--output-path", output_ttf,
         "--feature-writer", "None"])

    # Table copies use glyph IDs. Different orders cannot share layout tables.
    with TTFont(output_otf) as otf, TTFont(output_ttf) as ttf:
        if otf.getGlyphOrder() != ttf.getGlyphOrder():
            raise ValueError("OTF/TTF glyph orders differ; layout transfer is unsafe")
        revision = otf["head"].fontRevision
    table_args = build_sfntedit_args(output_otf, TABLES_FROM_OTF, work_dir)
    run(["sfntedit", "-x", table_args, output_otf])
    run(["sfntedit", "-a", table_args, output_ttf])

    # Keep TrueType-specific head fields. The compiled FEA owns the revision.
    with TTFont(output_otf) as otf, TTFont(output_ttf) as ttf:
        for tag in TABLES_FROM_OTF:
            if tag not in otf and tag in ttf:
                del ttf[tag]
        ttf["head"].fontRevision = revision
        ttf.save(output_ttf)

    with TTFont(output_otf) as otf, TTFont(output_ttf) as ttf:
        if "CFF2" not in otf or "gvar" not in ttf:
            raise ValueError("The build did not produce both variable outline formats")
        for tag in TABLES_FROM_OTF:
            if (tag in otf) != (tag in ttf):
                raise ValueError(f"OTF/TTF table presence differs: {tag}")
            if tag in otf and otf.getTableData(tag) != ttf.getTableData(tag):
                raise ValueError(f"OTF/TTF table transfer differs: {tag}")
        if otf["head"].fontRevision != ttf["head"].fontRevision:
            raise ValueError("OTF/TTF revisions differ")

    vf_dir = ROOT_DIR / "target" / ("VF_hinted" if args.hinted else "VF")
    vf_dir.mkdir(parents=True, exist_ok=True)
    for output in (output_otf, output_ttf):
        destination = vf_dir / output.name
        shutil.copy2(output, destination)
        print(f"Built {destination}", flush=True)


def main():
    args = get_args()
    work_dir = Path(tempfile.mkdtemp(prefix="SourceArabicSansVF-")).resolve()
    print(f"Build directory: {work_dir}", flush=True)
    try:
        build_vf(args, work_dir)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"VF build failed: {error}", file=sys.stderr)
        return 1
    finally:
        if args.debug:
            print(f"Kept build directory: {work_dir}", flush=True)
        else:
            shutil.rmtree(work_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
