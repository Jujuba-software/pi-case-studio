/* SPDX-License-Identifier: MIT */
import {cp, stat, writeFile} from "node:fs/promises";
import path from "node:path";

const sources = {
  "replicad-opencascadejs-build.tar.gz":
    "https://codeload.github.com/sgenoud/replicad/tar.gz/5e4ad9bb5a35bb9ae0571e91c25fa1897ba0570c",
  "opencascadejs-3.1.0.tar.gz":
    "https://codeload.github.com/taucad/opencascade.js/tar.gz/341fa789f49ce73db76a0209d89ae518cc64a52d",
  "occt-source.tar.gz":
    "https://codeload.github.com/Open-Cascade-SAS/OCCT/tar.gz/b8f597c677811d1f9f4d8a97f5ae2825c0353a42",
  "OCCT_LGPL_EXCEPTION.txt":
    "https://raw.githubusercontent.com/Open-Cascade-SAS/OCCT/b8f597c677811d1f9f4d8a97f5ae2825c0353a42/OCCT_LGPL_EXCEPTION.txt",
};

export async function publishSources(out, cache = process.env.CASE_KERNEL_SOURCES) {
  await Promise.all(Object.entries(sources).map(async ([name, url]) => {
    const output = path.join(out, name);
    if (await stat(output).then(info => info.size > 0, () => false)) return;
    const cached = cache && path.join(cache, name);
    if (cached && await stat(cached).then(info => info.size > 0, () => false)) {
      await cp(cached, output);
      return;
    }
    const response = await fetch(url, {signal: AbortSignal.timeout(100_000)});
    if (!response.ok) throw new Error(`Could not retrieve corresponding CAD source ${name} (${response.status}).`);
    await writeFile(output, Buffer.from(await response.arrayBuffer()));
  }));
}
