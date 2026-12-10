# Local OpenHMI showcase

The [Windows alpha release](https://github.com/votecoffee/OpenHMI/releases/tag/v0.1.0-alpha.1)
includes single-file EXE and portable ZIP Windows x64 downloads, plus a separate
`OpenHMI-Showcase-backup.zip`. This public example contains only local tags. It
does not replace the private live-PLC demo or require a controller.

1. Download and extract the application ZIP. Keep `OpenHMI.exe` and `_internal`
   together inside the extracted `OpenHMI` folder.
2. Double-click `Start-OpenHMI.cmd`, or run `OpenHMI.exe --open-browser`.
   Alternatively, run the single-file download with `--open-browser` directly.
3. Open **Projects**, enter a new imported project ID such as `Showcase`, select
   the showcase backup and choose **Import complete backup**. Open the imported
   project from the library list.
4. In the designer, confirm there are no PLC connections. Choose **Apply live**
   to release the import hold, then open the runtime viewer.
5. Enter a number between 0 and 100 in **Set tank level** and choose **Write
   value**. The bound tank updates and the historian records the live trace.
   **Test process alarm** raises an alarm with a cause and three recovery steps.
   Clear the switch and acknowledge the alarm after reviewing it.

This preview is unsigned. Production commissioning, target Windows/domain,
controller and operator-display acceptance remain separate. Stop the runtime
with Ctrl+C and wait for shutdown before replacing application files.

## Reproduce the example and media

Contributors with the repository Python/Node environments can create a fresh copy:

```powershell
$env:PYTHONPATH = (Get-Location).Path
.\.venv\Scripts\python.exe examples/build_showcase.py .local/showcase-new
node scripts/capture-showcase.mjs .local/showcase-new/Showcase.openhmi.sqlite3 <new-owned-capture-folder>
.\.venv\Scripts\python.exe scripts/encode-showcase.py <new-owned-capture-folder>/frames
```

Capture runs the actual app in headless Chrome with local data, performs UI writes
and switches the test alarm. It produces the large runtime/designer screenshots,
60 frames and SVG-derived logo/social-preview PNGs. The GIF encoder produces a
19.8-second animation. No customer data or controller access is involved.

The editable logo and social artwork are in `docs/media/*.svg`. The social preview
PNG is 1280 × 640 and can be selected in GitHub repository **Settings → Social
preview**. Brand artwork is original repository source under the project license.
