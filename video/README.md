# Demo video source

The demo video (`docs/dryshift-demo.mp4`, 2:59) is a [HyperFrames](https://hyperframes.heygen.com) composition built from real screens of a fresh DryShift install.

1. Install DryShift (`python3 install.py`) and leave it running.
2. In a HyperFrames project (`npx hyperframes init ds --example blank`), copy `gsap.min.js` from the `gsap` npm package into `ds/assets/`.
3. Capture the screens: `node shots.mjs <chrome> ds/assets http://127.0.0.1:8094 http://127.0.0.1:52794 <user> <password>` (Chrome from `npx hyperframes browser path`, an IRIS user that can open DeepSeeWeb in the SC namespace). Copy `docs/report-studio.png` to `ds/assets/rs-edit.png` and render the three pages of `docs/report-studio-sample.pdf` to `pdf1.png`, `pdf2.png` and `pdf3.png`.
4. `python3 make.py ds` writes `ds/index.html`; then `npx hyperframes render`.

The video has captions and no voice track, so a narration can be laid over it.
