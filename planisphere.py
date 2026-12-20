#!/usr/bin/python3
# planisphere.py
# -*- coding: utf-8 -*-
#
# The python script in this file makes the various parts of a model planisphere.
#
# Copyright (C) 2014-2026 Dominic Ford <https://dcford.org.uk/>
#
# This code is free software; you can redistribute it and/or modify it under
# the terms of the GNU General Public License as published by the Free Software
# Foundation; either version 2 of the License, or (at your option) any later
# version.
#
# You should have received a copy of the GNU General Public License along with
# this file; if not, write to the Free Software Foundation, Inc., 51 Franklin
# Street, Fifth Floor, Boston, MA  02110-1301, USA

# ----------------------------------------------------------------------------

"""
This is the top level script for drawing all the parts needed to build planispheres which work at a range of
different latitudes. They are rendered in PDF, SVG and PNG image formats.

Additionally, we use LaTeX to build a summary document for each latitude, which includes all of the parts needed
to build a planisphere for that latitude, and instructions as to how to put them together.
"""
import shutil
from pathlib import Path
import os
import subprocess
import time

from typing import Dict, Union

import text
from alt_az import AltAzGrid
from holder import Holder
from settings import fetch_command_line_arguments
from starwheel import StarWheel

# Create output directory
if os.path.exists("output"):
    shutil.rmtree("output")

os.makedirs("output/planispheres", exist_ok=True)
os.makedirs("output/planisphere_parts", exist_ok=True)

arguments: Dict[str, Union[int, str]] = fetch_command_line_arguments()
theme: str = arguments['theme']

# Render planisphere in all available languages
language: str
for language in text.text:

    # Render climates for latitudes at 5-degree spacings from 10 deg -- 85 deg, plus 52N
    latitude: float
    for latitude in [float(arguments['latitude'])]:
        # Do not make equatorial planispheres, as they don't really work
        if -10 < latitude < 10:
            continue

        # Boolean flag for which hemisphere we're in
        southern: bool = latitude < 0

        # A dictionary of common substitutions
        subs = {
            "dir_parts": "output/planisphere_parts",
            "dir_out": "output/planispheres",
            "abs_lat": abs(latitude),
            "ns": "S" if southern else "N",
            "lang": language,
            "lang_short": "" if language == "en" else "_{}".format(language),
            "lat_tag": f"{abs(latitude):.6f}".replace(".", "p")
        }

        settings: Dict[str, Union[str, float]] = {
            'language': language,
            'latitude': latitude,
            'theme': theme
        }

        # Render the various parts of the planisphere
        StarWheel(settings=settings).render_all_formats(
            filename="{dir_parts}/starwheel_{lat_tag}{ns}_{lang}".format(**subs)
        )

        Holder(settings=settings).render_all_formats(
            filename="{dir_parts}/holder_{lat_tag}{ns}_{lang}".format(**subs)
        )

        AltAzGrid(settings=settings).render_all_formats(
            filename="{dir_parts}/alt_az_grid_{lat_tag}{ns}_{lang}".format(**subs)
        )

        # Copy the PDF versions of the components of this astrolabe into LaTeX's working directory, to produce a
        # PDF file containing all the parts of this astrolabe
        os.makedirs("doc/tmp", exist_ok=True)

        shutil.copy2(
            "{dir_parts}/starwheel_{lat_tag}{ns}_{lang}.pdf".format(**subs),
            "doc/tmp/starwheel.pdf"
        )

        shutil.copy2(
            "{dir_parts}/holder_{lat_tag}{ns}_{lang}.pdf".format(**subs),
            "doc/tmp/holder.pdf"
        )

        shutil.copy2(
        "{dir_parts}/alt_az_grid_{lat_tag}{ns}_{lang}.pdf".format(**subs),
        "doc/tmp/altaz.pdf"
        )

        with open("doc/tmp/lat.tex", "wt") as f:
            f.write(r"${abs_lat:.6f}^\circ${ns}".format(**subs))

        # Wait for cairo to wake up and close the files
        time.sleep(1)

        # Build LaTeX documentation
        for build_pass in range(3):
            subprocess.run(
                ["pdflatex", "planisphere{lang_short}.tex".format(**subs)],
                cwd="doc",
                check=True
            )

        shutil.move(
            "doc/planisphere{lang_short}.pdf".format(**subs),
            "{dir_out}/planisphere_{lat_tag}{ns}_{lang}.pdf".format(**subs)
        )

        # For the English language planisphere, create a symlink with no language suffix in the filename
        if language == "en":
            shutil.copy2(
                "{dir_out}/planisphere_{lat_tag}{ns}_en.pdf".format(**subs),
                "{dir_out}/planisphere_{lat_tag}{ns}.pdf".format(**subs)
            )

        # Clean up the rubbish that LaTeX leaves behind
        for extension in ("*.aux", "*.log", "*.dvi", "*.ps", "*.pdf"):
            for file in Path("doc").glob(extension):
                file.unlink(missing_ok=True)

