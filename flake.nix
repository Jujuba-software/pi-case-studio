# SPDX-License-Identifier: MIT
{
  description = "CadQuery generators for the Raspberry Pi 5 P33 and Mega4 enclosures";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.11";

  outputs = { self, nixpkgs }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" "aarch64-darwin" ];
      forAllSystems = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});
      ocpEnv = pkgs: pkgs.lib.optionalString pkgs.stdenv.hostPlatform.isLinux ''
        export LD_LIBRARY_PATH="${pkgs.lib.makeLibraryPath (with pkgs; [
          stdenv.cc.cc.lib libglvnd mesa fontconfig freetype zlib expat
          libx11 libxext libxrender libxi libxmu libxt
        ])}"''${LD_LIBRARY_PATH:+":$LD_LIBRARY_PATH"}
      '';
    in
    {
      devShells = forAllSystems (pkgs: {
        default = pkgs.mkShell {
          packages = [ pkgs.python312 pkgs.nodejs ];
          shellHook = ocpEnv pkgs;
        };
      });

      apps = forAllSystems (pkgs:
        let
          app = name: description: command: {
            type = "app";
            meta.description = description;
            program = toString (pkgs.writeShellScript "rpi5-p33-cad-${name}" ''
              set -euo pipefail
              export PATH="${pkgs.python312}/bin:$PATH"
              ${ocpEnv pkgs}
              ${command}
            '');
          };
          generate = format: ''./scripts/run_cq.sh scripts/generate.py --format ${format} "$@"'';
        in
        {
          setup = app "setup" "Create the local CadQuery virtual environment" "./scripts/run_cq.sh --setup";
          "3mf" = app "3mf" "Generate print-oriented 3MF parts" (generate "3mf");
          step = app "step" "Generate native STEP parts and assemblies" (generate "step");
          all = app "all" "Generate both CAD formats" (generate "all");
          test = app "test" "Run CAD and export tests" ''./scripts/run_cq.sh -m unittest discover -s tests "$@"'';
        });
    };
}
