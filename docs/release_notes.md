# Release Notes

## Upcoming Release

### New Features and Major Changes

* 

### Minor Changes and Bug Fixes

* `TSSBlock/TUBSCfg-DP.txt` gives 1 as the number of ComputeConfig, so that SMS++ reads the ComputeConfig that follows instead of skipping it. See [PR #151](https://github.com/SPSUnipi/pySMSpp/pull/151)


## Version v0.4.0

### New Features and Major Changes

* Drop deprecated `computational_time` property. See [PR #148](https://github.com/SPSUnipi/pySMSpp/pull/148)

### Minor Changes and Bug Fixes

* `InvestmentBlockSolver` calls `investmentblock_solver` with `-o` and reads the objective from the line `Solution value:`, the value of the outer Solver, and no longer from the first line `Fi* =` of the log, which belongs to an inner Solver when this logs too, as the Lagrangian dual of `TSSBlock/InnerBCfg-LD.txt`; without that line it reads the last line `Fi* =`, as `InvestmentBlockTestSolver.parse_solver_log()` now does. See [PR #149](https://github.com/SPSUnipi/pySMSpp/pull/149)

* `InvestmentBlock.csv` describes the dimensions `ObjectiveSense` and `ScenarioDecomposition` of InvestmentBlock, so that an InvestmentBlock built with them no longer fails with `Attribute ... not found in block InvestmentBlock`. See [PR #149](https://github.com/SPSUnipi/pySMSpp/pull/149)

* The docstring of `SMSPPSolverTool.__init__` no longer says that the option `-o` is added by default, which it is not. See [PR #150](https://github.com/SPSUnipi/pySMSpp/pull/150)

* `SDDPSolver.parse_solver_log()` reads the bounds and the status from the line `Solve k:` of `sddp_solver` when the log of the SDDPSolver has no values, as with `intLogVerb 0`, where it failed with an `AttributeError`. See [PR #146](https://github.com/SPSUnipi/pySMSpp/pull/146)

* Restore the words lost in the comment of `Method` in `InvestmentBlock/MPCfg.txt`. See [PR #145](https://github.com/SPSUnipi/pySMSpp/pull/145)

* The BundleSolver of the templates that use HiGHS uses the trust region (`intMPStbl 4`), whose master is a linear program: `InvestmentBlock/BSPar.txt`, `TSSBlock/TSSBSCfg-IB.txt`, the Lagrangian duals of `TSSBlock` (`TSSBSCfg-LD-IP.txt`, `TSSBSCfg-LD-IP-par.txt`, `TSSBSCfg-LDLD.txt`, `TSSBSCfg-PPH.txt`, `TSSBSCfg-LDrec.txt`, `TSSBSCfg-LDrec-par.txt`), the master of `TSSBSCfg-BDS-CVX-LD.txt`, the stages of `SDDPBlock/SDDPSCfg-LD.txt` and the Lagrangian dual of `SVMBlock/SVMSCfg-LD.txt`. With the proximal stabilization the active set method of HiGHS failed on the quadratic master, and the solves stopped with an error, stalled or ended away from the optimum. See [PR #144](https://github.com/SPSUnipi/pySMSpp/pull/144)

* The `-par` templates `TSSBlock/TSSBSCfg-LD-IP-par.txt`, `TSSBlock/TSSBSCfg-LDLD-par.txt` and `TSSBlock/TSSBSCfg-LDrec-par.txt` consume the components of the ParallelBundleSolver as they complete (`intParFrm 0`), so that no thread waits for another, rather than in a fixed order. See [PR #143](https://github.com/SPSUnipi/pySMSpp/pull/143)

* Remove `intHomogeneousDirection` from `TSSBlock/BDSSMILPCfg.txt`, `TSSBlock/BDSSCfg-HiGHS.txt` and `TSSBlock/BSCfg-IB.txt`: since smspp-project v0.8.0 the multipliers of a Farkas certificate are those without the costs whatever it is, and the next release of SMS++ no longer has the parameter. See [PR #142](https://github.com/SPSUnipi/pySMSpp/pull/142)


## Version v0.3.0

### New Features and Major Changes

* Add the templates `TSSBlock/TSSBSCfg-BDS-HiGHS.txt`, the Benders decomposition of a two-stage problem with HiGHS in the master and in the subproblems, and `TSSBlock/TSSBSCfg-BDS-HiGHS-UC.txt`, the same for scenarios that are unit commitments, which recovers a feasible solution with each scenario a MILP at the design of the master. See [PR #138](https://github.com/SPSUnipi/pySMSpp/pull/138)

### Minor Changes and Bug Fixes

* Fix the feasibility cuts of the Benders configuration `TSSBlock/BDSSMILPCfg.txt`, whose subproblems give the multipliers of the columns of a Farkas certificate without the costs (`intHomogeneousDirection 1`). See [PR #135](https://github.com/SPSUnipi/pySMSpp/pull/135)
* Support newer numpy and netcdf. See [PR #136](https://github.com/SPSUnipi/pySMSpp/pull/136)
* Drop unnecessary dependencies mypy and h5py. See [PR #137](https://github.com/SPSUnipi/pySMSpp/pull/137)
* Stabilize tests with smspp-project v0.8.0. See [PR #140](https://github.com/SPSUnipi/pySMSpp/pull/140)


## Version v0.2.0

### New Features and Major Changes

* Add unstack function and option to optimize to support reading the solutions that SMS++ writes stacked in one group (e.g. the scenarios of a `TwoStageStochasticBlockSolution`, the units and the networks of a `UCBlockSolution`); `Attribute`, `Dimension`, `Variable` and `Dict` support `copy.copy()` and `copy.deepcopy()`. See [PR #132](https://github.com/SPSUnipi/pySMSpp/pull/132)

### Minor Changes and Bug Fixes

* Add `total_time` for the total optimization time and deprecate alias `computational_time`. See [PR #134](https://github.com/SPSUnipi/pySMSpp/pull/134)

* Track the solver-reported `compute_time` in seconds and `NaN` when absent. See [PR #133](https://github.com/SPSUnipi/pySMSpp/pull/133)

* Revision of `InnerBCfg.txt` and `InnerBCfg-LD.txt` of `TSSBlock` to adapt to latest SMS++ standard to create a stochastic inner Block into one per scenario. See [PR #130](https://github.com/SPSUnipi/pySMSpp/pull/130)


## Version v0.1.0

### New Features and Major Changes

* Prepare pysmspp to support smspp-project version 0.7.0

### Minor Changes and Bug Fixes

* Write the templates that use the BundleSolver for the BundleSolver 2.0, whose master is configured by the new `MPBCfg.txt` (HiGHS) or `MPBCfg_grb.txt` (Gurobi). See [PR #116](https://github.com/SPSUnipi/pySMSpp/pull/116)

* Add templates for the two-stage instances whose scenario is a unit commitment: the MILP (`TSSBSCfg-IP.txt`), the Lagrangian dual of the scenarios (`TSSBSCfg-LD-IP.txt`), the chain of two duals (`TSSBSCfg-LDLD.txt`), the recursive Lagrangian dual (`TSSBSCfg-LDrec.txt`) and the PrimalProximalHeur, which gives a feasible solution (`TSSBSCfg-PPH.txt`), the three duals also with a ParallelBundleSolver (`-par`), and the continuous relaxation with Gurobi (`TSSBSCfg-LP.txt`) and with PIPS-IPM++ (`TSSBSCfg-PIPS.txt`). See [PR #116](https://github.com/SPSUnipi/pySMSpp/pull/116)

* Add the templates of the BendersDecompositionSolver for the Benders form of a two-stage problem (`TSSBSCfg-BDS.txt`, `BDSMCfg.txt`, `BDSSCfg.txt`), and of the InvestmentBlock over a TSSB or an MSSB (`TSSBSCfg-IB.txt`, `BSCfg-IB.txt`). The Solver of the block inside an InvestmentBlock is given by its OBlockConfig (`IBOCfg.txt`, `IFCfg.txt`) through the `InvestmentBlock` entry of `InnerBCfg.txt`, which `smspp_investmentblock_solver` reads by default, in `InvestmentBlock/` and in `TSSBlock/`: the tool requires a `BlockConfig` since SMS++ tools 22ccfec, and stops without it. See [PR #116](https://github.com/SPSUnipi/pySMSpp/pull/116)

* Ship `UCBlock/InnerBCfg.txt`, which `smspp_ucblock_solver` reads by default, so that a UCBlock with a PolyhedralFunctionBlock (e.g., the future value of the water of a HydroSystemUnitBlock) is solved with the function linearized, as a :MILPSolver needs; the other sub-Blocks keep their formulation. See [PR #126](https://github.com/SPSUnipi/pySMSpp/pull/126)

* Keep `pymdown-extensions` below 12 under Python 3.10, the Python of the documentation build, where `mkdocstrings` stops at 1.0.6, which fails with it (`Highlight.__init__() missing 1 required positional argument: 'md'`). See [PR #127](https://github.com/SPSUnipi/pySMSpp/pull/127)

* Set smspp-project 0.7.0 for CI. See [PR #128](https://github.com/SPSUnipi/pySMSpp/pull/128)


## Version v0.0.14

### New Features and Major Changes

* Add the `Support Vector Machines` example, which runs SMS++ and scikit-learn side by side on the same train/test split, k-fold cross-validation and grid of hyper-parameters. See [PR #109](https://github.com/SPSUnipi/pySMSpp/pull/109)

* Add support for the SVCBlock and the SVRBlock, i.e., the training problem of a Support Vector Machine, with the `SVMSolver` tool, the configuration templates of the `SVMBlock` folder and the model selection the tool performs (hold-out, k-fold cross-validation and grid search). The templates include `SVMSCfg-libsvm.txt`, which trains the model with LIBSVM: the example compares it with `libsvm-official` and with scikit-learn, i.e., the same library called from Python. See [PR #109](https://github.com/SPSUnipi/pySMSpp/pull/109)

### Minor Changes and Bug Fixes

* Look up the attributes of a Block with a boolean mask rather than with `DataFrame.query`, which parsed an expression at every lookup and took about a third of the construction of the model of a large PyPSA network. See [PR #115](https://github.com/SPSUnipi/pySMSpp/pull/115)

* Give Gurobi, in the `TSSBlock/TSSBSCfg_grb.txt` template, the options PyPSA-Eur gives it (barrier without crossover, a tolerance of 1e-5, no dualization and no fill-in from the aggregation), where it passed none. See [PR #117](https://github.com/SPSUnipi/pySMSpp/pull/117)

* Update the shipped `BlockConfig` files to the current format: SMS++ now reads a version number after the differential flag and the structure `Configuration` first, so the shipped file was rejected, with the `-B` option silently having no effect. See [PR #110](https://github.com/SPSUnipi/pySMSpp/pull/110)

* Specify local directory when running solvers through `SMSPPSolverTool`: the current working directory is now set to the network directory. See [PR #112](https://github.com/SPSUnipi/pySMSpp/pull/112)

* Take the status of a run from the one SMS++ returned rather than from a finite objective value: a run that stops on a time limit, on an iteration limit or on an inexact oracle prints a value too, and that value was read as a success. A tool now keeps the status as a number, `status_code`, and answers `is_optimal`, and the codes are named in `SMSPP_STATUS`. See [PR #114](https://github.com/SPSUnipi/pySMSpp/pull/114)

* Mirror the repository to its GitLab copy, `smspp/pysmspp`, at every push on `main`: SMS++ lives on GitLab and mirrors itself to GitHub, pySMSpp is the one going the other way round. See [PR #108](https://github.com/SPSUnipi/pySMSpp/pull/108)

* Make matplotlib optional [PR #118](https://github.com/SPSUnipi/pySMSpp/pull/118)

* Drop h5py constraint from toml [PR #119](https://github.com/SPSUnipi/pySMSpp/pull/119)


## Version v0.0.13

### Minor Changes and Bug Fixes

* Support for SDDPBlock and SDDPSolver added. See [PR #106](https://github.com/SPSUnipi/pySMSpp/pull/106)


## Version v0.0.12

### Minor Changes and Bug Fixes

* [Add gurobi for inner-solver config for InvestmentBlock #104](https://github.com/SPSUnipi/pySMSpp/pull/104)

* [Limit to numpy 2.3 for deprecations #103](https://github.com/SPSUnipi/pySMSpp/pull/103)


## Version v0.0.11

### New Features and Major Changes

* [Move default solver TSSB to highs #101](https://github.com/SPSUnipi/pySMSpp/pull/101)


## Version v0.0.10

### New Features and Major Changes

* [Deprecate InvestmentBlockTestSolver #100](https://github.com/SPSUnipi/pySMSpp/pull/100)


## Version v0.0.9

## Upcoming Release

### New Features and Major Changes

* [Add HydroSystemsUnitBlock #97](https://github.com/SPSUnipi/pySMSpp/pull/97)
* [Support python 3.10+: move from os.set_blocking to queue + threading for non-blocking subprocess output PR #95](https://github.com/SPSUnipi/pySMSpp/pull/95)

### Minor Changes and Bug Fixes

* [Enable logging in template gurobi #96](https://github.com/SPSUnipi/pySMSpp/pull/96)


## Version v0.0.8

### New Features and Major Changes

* [Add draft config for SDDPBlock PR #93](https://github.com/SPSUnipi/pySMSpp/pull/93)

### Minor Changes and Bug Fixes

* [Add architecture to documentation PR #94](https://github.com/SPSUnipi/pySMSpp/pull/94)


## Version v0.0.7

### Minor Changes and Bug Fixes

* [Include and update BSCfg and BSPar for InvestmentBlock commit #8afcf45](https://github.com/SPSUnipi/pySMSpp/commit/8afcf450d1084113ecffc6b1db146a15853add0f)


## Version v0.0.6

### New Features and Major Changes

* [Add quantities for time-variant quantities of DCNetworkBlock PR #91](https://github.com/SPSUnipi/pySMSpp/pull/91)


## Version v0.0.5

### New Features and Major Changes

* [Introduce StandingBatteryRho commit #6bed141](https://github.com/SPSUnipi/pySMSpp/tree/6bed141bad8a414f960f58f954b77ab052f7d00d)


## Version v0.0.4

### New Features and Major Changes

* [Provide InvestmentBlockSolver and InvestmentSolver PR #87](https://github.com/SPSUnipi/pySMSpp/pull/87)

### Minor Changes and Bug Fixes

* [Enhance block support for block.add commit #9e5106d](https://github.com/SPSUnipi/pySMSpp/commit/9e5106d7fd9114f6916b23e04582700c52e235ab)
* [Improved Unit commitment parameters for ThermalUnitBlock, correct LineName in UCBlock PR #88](https://github.com/SPSUnipi/pySMSpp/pull/88)
* [Include MaxGeneration and MinGeneration for IntermittentUnitBlock PR #89](https://github.com/SPSUnipi/pySMSpp/pull/89)


## Version v0.0.3

### New Features and Major Changes

* [Introduce example on input/output operations and introduce solution object into the example PR #80](https://github.com/SPSUnipi/pySMSpp/pull/80)
* [Revise SMSPPSolverTool.is_available to support shell option and move shell option to constructor of SMSPPSolverTool PR #78](https://github.com/SPSUnipi/pySMSpp/pull/78)
* [Enable shell option in SMSNetwork.optimize PR #77](https://github.com/SPSUnipi/pySMSpp/pull/77)
* [Enable shell option in subprocess of tools and generalize options: add explicit solverconfig option and kwargs to generalize options PR #73](https://github.com/SPSUnipi/pySMSpp/pull/73)
* [Generalize solver_log PR #72](https://github.com/SPSUnipi/pySMSpp/pull/72)
* [Convert documentation from Sphinx/RST to MkDocs PR #68](https://github.com/SPSUnipi/pySMSpp/pull/68)
* [Add `plot()` methods to `Variable` and `Block` PR #66](https://github.com/SPSUnipi/pySMSpp/pull/66)
* [Enable functional building of a TSSB block with test PR #64](https://github.com/SPSUnipi/pySMSpp/pull/64)
* [Add TSSB solver PR #58](https://github.com/SPSUnipi/pySMSpp/pull/58)
* [Enable creation of general blocks PR #54](https://github.com/SPSUnipi/pySMSpp/pull/54)
* [Implement Attribute and Dimension as first-class objects PR #51](https://github.com/SPSUnipi/pySMSpp/pull/51)
* [Add TSSB Block structure creation PR #49](https://github.com/SPSUnipi/pySMSpp/pull/49)
* [Add block tree visualization utility PR #39](https://github.com/SPSUnipi/pySMSpp/pull/39)
* [Add is_smspp_installed() to check SMS++ installation PR #41](https://github.com/SPSUnipi/pySMSpp/pull/41)

### Minor Changes and Bug Fixes

* [Revise tssb definition PR #83](https://github.com/SPSUnipi/pySMSpp/pull/83)
* [Add NodeName and LineName to UCBlock, name to UnitBlocks PR #81](https://github.com/SPSUnipi/pySMSpp/pull/81)
* [Add show_all to print_tree commit a8127da](https://github.com/SPSUnipi/pySMSpp/commit/a8127da0e056c0a58c872b0f66b2fc4116747530)
* [Improve print_tree: add counts and drop brackets when block_type is missing PR #45](https://github.com/SPSUnipi/pySMSpp/pull/45)
* [Improve docstrings and package-level documentation PR #47](https://github.com/SPSUnipi/pySMSpp/pull/47)
* [Clean smspp tools options PR #48](https://github.com/SPSUnipi/pySMSpp/pull/48)
* [Rename parse_ucblock_solver_log into parse_solver_log PR #55](https://github.com/SPSUnipi/pySMSpp/pull/55)
* [Remove sequential dependency between SMS++ test jobs PR #57](https://github.com/SPSUnipi/pySMSpp/pull/57)
* [Enable empty block_type on Block construction PR #63](https://github.com/SPSUnipi/pySMSpp/pull/63)
* [Use conda package smspp-project for ReadTheDocs builds PR #43](https://github.com/SPSUnipi/pySMSpp/pull/43)
* [Fixed test.yml for macOS PR #38](https://github.com/SPSUnipi/pySMSpp/pull/38)


## Version v0.0.2

### New Features and Major Changes

* [Block constructor PR #5](https://github.com/SPSUnipi/pySMSpp/pull/5)
* [Added DesignNetworkBlock PR #29](https://github.com/SPSUnipi/pySMSpp/pull/29)
* [UC/Investment configs + IntermittentUnitBlock updates PR #27](https://github.com/SPSUnipi/pySMSpp/pull/27)
* [Add hyperarcs PR #21](https://github.com/SPSUnipi/pySMSpp/pull/21)
* [Add Solution object PR #12](https://github.com/SPSUnipi/pySMSpp/pull/12)
* [Add result.solution PR #16](https://github.com/SPSUnipi/pySMSpp/pull/16)
* [Move to highs as default for InvestmentBlock PR #15](https://github.com/SPSUnipi/pySMSpp/pull/15)
* [Enable online logging and resource tracking PR #31](https://github.com/SPSUnipi/pySMSpp/pull/31)

### Minor Changes and Bug Fixes

* [Add SMS++ installation to CI PR #6](https://github.com/SPSUnipi/pySMSpp/pull/6)
* [Add SMS++ in readthedocs workflow PR #9](https://github.com/SPSUnipi/pySMSpp/pull/9)
* [Test windows in CI PR #10](https://github.com/SPSUnipi/pySMSpp/pull/10)
* [Avoid use of match PR #19](https://github.com/SPSUnipi/pySMSpp/pull/19)
* [Update creation of path in windows PR #32](https://github.com/SPSUnipi/pySMSpp/pull/32)
* [Fix CI PR #28](https://github.com/SPSUnipi/pySMSpp/pull/28)


## Version v0.0.1 - Initial Release

### New Features and Major Changes

* Prototype definition of `Attribute`, `Variable`, `Block`, and `SMSNetwork` classes.
* Initial implementation of `SMSPPSolverTool` for UCBlock and InvestmentBlock.
* Documentation with Sphinx and ReadTheDocs.
* Implementation of proper CI with GitHub Actions, including testing on Linux, Windows, and macOS.


## Release Process

* Checkout a new release branch `git checkout -b release-v0.x.x`.
* Finalise release notes at `docs/release_notes.md`.
* Update version number in `pyproject.toml`.
* Open, review, and merge pull request for branch `release-v0.x.x`.
  Make sure to close issues and PRs or the release milestone with it (e.g. closes #X).
  Run `pre-commit run --all-files` locally and fix any issues.
* Update and checkout your local `main` and tag a release with `git tag v0.x.x`, `git push`, `git push --tags`.
  Include release notes in the tag message using the GitHub UI.
