# Third-party software

Label Printer's own code is MIT-licensed (see [LICENSE](LICENSE)). It depends on the packages below,
which are installed with pip. The programs on the downloads page include them, with their licence texts
in the `licenses` folder. Their licences all allow this, also commercially, as long as their notices
are kept.

| Package | Licence | Used for |
|---|---|---|
| [ReportLab](https://www.reportlab.com/) | BSD | drawing the labels and the PDF |
| [charset-normalizer](https://github.com/jawah/charset_normalizer) | MIT | needed by ReportLab |
| [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) (PDFium) | Apache-2.0 / BSD-3-Clause | the picture of a label |
| [Pillow](https://python-pillow.org/) | MIT-CMU | pictures |
| [pywebview](https://pywebview.flowrl.com/) | BSD-3-Clause | the window |
| [Bottle](https://bottlepy.org/), [proxy_tools](https://github.com/jtushman/proxy_tools) | MIT | needed by pywebview |
| [Python.NET](https://pythonnet.github.io/), [clr_loader](https://github.com/pythonnet/clr-loader) | MIT | needed by pywebview on Windows |
| [PyObjC](https://pyobjc.readthedocs.io/) | MIT | needed by pywebview on the Mac |
| Python | PSF | runs the program |

Fonts, included in the source:

| Font | Licence | Used for |
|---|---|---|
| [Carlito](https://github.com/googlefonts/carlito) | [SIL OFL 1.1](src/label_printer/assets/fonts/OFL-Carlito.txt) | the labels, on a computer without Calibri |
| [Atkinson Hyperlegible Next and Mono](https://www.brailleinstitute.org/freefont/) | SIL OFL 1.1 (beside the fonts) | the window |

Build tools (not part of the source):

- **PyInstaller.** GPL-2.0 with an exception that allows distributing the programs it makes under
  any licence.
- **Inno Setup.** Its licence allows distributing the installers it makes.
