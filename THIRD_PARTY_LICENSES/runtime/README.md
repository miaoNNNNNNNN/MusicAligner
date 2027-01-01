# Python runtime

The PyInstaller-built MusicAligner executables bundle the CPython 3.12.10 runtime and standard library.

- `Python-3.12.10-LICENSE.txt` is the PSF License Agreement plus the history of the software, taken from the CPython 3.12.10 installation used to build the release (upstream: https://github.com/python/cpython/blob/3.12/LICENSE).
- SPDX: PSF-2.0 for CPython itself. Bundled third-party modules in the standard library are covered in the license history section of the same file.
- The release binaries also bundle Microsoft Visual C++ runtime DLLs (`msvcp140.dll`, `vcruntime140.dll`, `vcruntime140_1.dll` and related files, shipped by the PySide6 / numpy / Shapely wheels and/or the Python installation). Their use and redistribution are governed by Microsoft's Visual C++ Redistributable license; see https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist . No Microsoft license text is included in this bundle.
