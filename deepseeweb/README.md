# Report Studio for DeepSeeWeb

Implements InterSystems Ideas [DPI-I-282 "PDF reports for IRIS BI"](https://ideas.intersystems.com/ideas/DPI-I-282) inside [DeepSeeWeb](https://github.com/intersystems-community/DeepSeeWeb).

- `report-studio.patch`: the change to DeepSeeWeb, as one commit on top of upstream `dbe7566` (DeepSeeWeb 4.0.33). New code lives in `src/app/components/report/`. The header gets a **Report Studio** button on every dashboard.
- `dsw-report-studio.zip`: the production build of that commit. `install.py` checks its SHA-256 and copies it over the DeepSeeWeb web files that IPM installs (`zpm "install dsw"`), at `/usr/irissys/csp/dsw/`.

Build it yourself:

```sh
git clone https://github.com/intersystems-community/DeepSeeWeb.git
cd DeepSeeWeb
git checkout dbe7566
git am ../dryshift/deepseeweb/report-studio.patch
npm ci
npx ng build --configuration=production
```

The build lands in `dist/`. Copy its contents to the `/dsw` web application folder of any IRIS instance that has MDX2JSON and DeepSeeWeb installed.

What it does, how widgets are drawn and how the PDF is written is described in the DeepSeeWeb README section **Report Studio** that the patch adds.
