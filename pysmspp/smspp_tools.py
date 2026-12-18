import logging
import os
import queue
import re
import subprocess
import threading
import time
from pathlib import Path

import numpy as np
import psutil

# the status a Solver of SMS++ returns, as Solver.h defines it: anything but
# kOK means the value at hand is not a proved optimum, and some of them,
# kLowPrecision in particular, come with a value that looks like one
SMSPP_STATUS = {
    0: "kUnEval",
    1: "kStillEval",
    10: "kOK",
    11: "kStopTime",
    12: "kStopIter",
    13: "kInfeasible",
    14: "kUnbounded",
    15: "kStopped",
    18: "kError",
    20: "kLowPrecision",
}

SMSPP_OK_STATUS = 10

logger = logging.getLogger(__name__)


def _status_code_of(status):
    """
    The number in what a tool prints as the status of its Solver, be it
    "10 (Success)" or "10", and None where there is no number in it.
    """
    res = re.search(r"-?\d+", "" if status is None else str(status))
    return None if res is None else int(res.group())


def _enqueue_pipe_lines(pipe, stream_name, messages):
    try:
        for line in iter(pipe.readline, ""):
            messages.put((stream_name, line))
    finally:
        pipe.close()


def _drain_pipe_messages(messages, logging=False):
    msg_out = ""
    msg_err = ""

    while True:
        try:
            stream_name, msg = messages.get_nowait()
        except queue.Empty:
            break

        if stream_name == "stderr":
            msg_err += msg
        else:
            msg_out += msg

        if logging:
            print(msg, end="")

    return msg_out, msg_err


class SMSPPSolverTool:
    """
    Base class for the SMS++ solver tools.
    """

    def __init__(
        self,
        solver_path: Path | str,
        fp_network: Path | str | None = None,
        configfile: Path | str | None = None,
        fp_log: Path | str | None = None,
        fp_solution: Path | str | None = None,
        configsolution: Path | str | None = None,
        help_option: str = "-h",
        shell: bool = False,
        **kwargs,
    ):
        """
        Constructor for an abstract SMSPPSolverTool. Option arguments coincide with the options of the SMS++ solver tools. Additional options can be passed through kwargs. Option "-o" is automatically added to kwargs with value None if not provided, to allow logging the solution.

        Parameters
        ----------
        solver_path : str
            The name or path of the executable file.
        fp_network : Path | str, optional
            Path to the SMSpp network to solve, by default None.
            When provided, automatically the option "-p" is added to the executable call to specify the folder of the network file.
        configfile : Path | str, optional
            Path to the configuration file, by default None.
            This option specifies the solver configuration with option "-S" when provided.
            The folder of the configuration file is also specified automatically with option "-c" when provided.
        fp_log : Path | str, optional
            When provided, the solver log is saved to the specified log file, by default None.
        fp_solution : Path | str, optional
            Path to the solution file, by default None.
            When provided, option "-O" is added to the executable call to specify the output solution file.
        configsolution : Path | str, optional
            Path to the configuration solution file, by default None.
            When provided, option "-C" is added to the executable call to specify the configuration solution file.
        help_option : str, optional
            The option to display the help message, by default "-h".
        shell : bool, optional
            Whether to execute the command through the shell. Defaults to False.
        **kwargs
            Additional keyword arguments to pass as options to the function.
            The keys of the kwargs should be the option name, and the value should be the option value.
            For example, if the function has an option "-x" that takes a value, the kwargs should include {"x": value}.
        """
        if isinstance(solver_path, Path):
            self._solver_path = str(solver_path.resolve())
        else:
            self._solver_path = str(solver_path)
        self._help_option = help_option

        self.fp_network = (
            None if fp_network is None else str(Path(fp_network).resolve())
        )
        self.configfile = (
            None if configfile is None else str(Path(configfile).resolve())
        )
        self.configsolution = (
            None if configsolution is None else str(Path(configsolution).resolve())
        )
        self.fp_log = None if fp_log is None else str(Path(fp_log).resolve())
        self.fp_solution = (
            None if fp_solution is None else str(Path(fp_solution).resolve())
        )

        self._shell = shell

        self._status = None
        self._status_code = None
        self._log = None
        self._objective_value = None
        self._lower_bound = None
        self._upper_bound = None
        self._solution = None
        self._compute_time = np.nan
        self._subprocess_time = None
        self._solution_time = None
        self._total_time = None
        self._kwargs = kwargs

        if "c" in self._kwargs:
            raise ValueError(
                "Option 'c' is reserved for the configuration file directory."
            )
        if "p" in self._kwargs:
            raise ValueError("Option 'p' is reserved for the network file directory.")

    def calculate_executable_call(self):
        """
        Generate the standard command-line call for SMS++ solvers and can be customized by subclasses.

        Returns
        -------
        list[str]
            The command array to execute the solver.
        """
        if self.configfile is None:
            raise ValueError("configfile must be provided (non-None).")
        if self.fp_network is None:
            raise ValueError("fp_network must be provided (non-None).")
        configdir, configfile = os.path.split(self.configfile)
        networkdir, networkfile = os.path.split(self.fp_network)
        command = [
            self._solver_path,
            networkfile,
            "-S",
            configfile,
        ]
        if len(configdir) > 0:
            command += ["-c", os.path.join(configdir, "")]
        if len(networkdir) > 0:
            command += ["-p", os.path.join(networkdir, "")]
        if self.fp_solution is not None:
            command += ["-O", self.fp_solution]
        if self.configsolution is not None:
            command += ["-C", self.configsolution]

        for option, value in self._kwargs.items():
            if value == "" or value is None:
                command += [f"-{option}"]
            else:
                command += [f"-{option}", str(value)]

        return command

    def __repr__(self):
        """
        Return a string representation of the solver tool.

        Returns
        -------
        str
            A formatted string showing key solver properties.
        """
        return f"{type(self).__name__}\n\t\n\tsolver_name={self._solver_path}\n\tstatus={self.status}\n\tconfigfile={self.configfile}\n\tfp_network={self.fp_network}\n\tfp_solution={self.fp_solution}"

    def help(self, print_message=True):
        """
        Print the help message of the SMS++ solver tool.

        >>> solver.help()

        Parameters
        ----------
        print_message : bool, optional
            Whether to print the message, by default True.

        Returns
        -------
        The help message.
        """
        result = subprocess.run(
            [self._solver_path, self._help_option],
            capture_output=True,
            shell=self._shell,
            check=False,
        )
        msg = result.stdout.decode("utf-8") + os.linesep + result.stderr.decode("utf-8")
        if print_message:
            print(msg)
        return msg

    def optimize(self, logging=True, tracking_period=0.1, unstack=True):
        """
        Run the SMSPP Solver tool.

        Parameters
        ----------
        logging : bool
            When true, logging is provided, including the executable call.
        tracking_period : float
            Delay in seconds between resource usage tracking samples.
        unstack : bool
            When true, the parts that SMS++ stacks in one group of the solution
            are read as one sub-Block each [see Block.unstack()].
        """
        from pysmspp import SMSNetwork
        from pysmspp.block import _has_stacks

        if not Path(self.configfile).exists():
            raise FileNotFoundError(
                f"Configuration file {self.configfile} does not exist."
            )
        if not Path(self.fp_network).exists():
            raise FileNotFoundError(f"Network file {self.fp_network} does not exist.")

        command_raw = self.calculate_executable_call()
        command_str = " ".join(command_raw)
        command = command_raw if not self._shell else command_str

        start_time = time.time()
        if logging:
            print(f"Executing command:\n{command_str}\n")

        # Set current directory to network directory
        networkdir, _ = os.path.split(self.fp_network)

        process = psutil.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            shell=self._shell,
            cwd=networkdir,
        )
        pipe_messages = queue.Queue()
        stdout_thread = threading.Thread(
            target=_enqueue_pipe_lines,
            args=(process.stdout, "stdout", pipe_messages),
            daemon=True,
        )
        stderr_thread = threading.Thread(
            target=_enqueue_pipe_lines,
            args=(process.stderr, "stderr", pipe_messages),
            daemon=True,
        )
        stdout_thread.start()
        stderr_thread.start()
        process.cpu_percent()  # initialize cpu percent calculation

        self._log = ""
        log_error = ""

        peak_memory = 0
        peak_cpu = 0

        loop = True
        while loop:
            if process.poll() is not None:
                loop = False
            else:
                try:
                    # capture resource usage when process is active
                    mem = process.memory_info().rss
                    cpu = process.cpu_percent()

                    # track the peak utilization of the process
                    peak_memory = max(peak_memory, mem)
                    peak_cpu = max(peak_cpu, cpu)
                except psutil.NoSuchProcess:
                    pass

            # read from process without stopping it
            msg_out, msg_err = _drain_pipe_messages(pipe_messages, logging)

            self._log += msg_out + msg_err
            log_error += msg_err

            time.sleep(tracking_period)

        # finalize logging
        stdout_thread.join()
        stderr_thread.join()
        msg_out, msg_err = _drain_pipe_messages(pipe_messages, logging)

        self._log += msg_out + msg_err
        log_error += msg_err

        # add memory info to logging
        self._subprocess_time = time.time() - start_time

        msg = f"Peak CPU Usage: {peak_cpu:.2f} %"
        msg += f"\nPeak Memory Usage: {peak_memory / (1024**2):.2f} MB"
        msg += f"\nTotal Time: {self._subprocess_time:.2f} seconds\n"

        self._log += msg
        if logging:
            print(msg)

        self.parse_solver_log()

        if process.returncode != 0:
            raise ValueError(
                f"Failed to run {self._solver_path} with error log:\n{log_error}\n\nFull log:\n{self._log}"
            )

        # write output to file, if option passed
        if self.fp_log is not None:
            Path(self.fp_log).parent.mkdir(parents=True, exist_ok=True)
            with open(self.fp_log, "w") as f:
                f.write(self._log)

        # sets the solution object
        start_solution_time = time.time()
        if self.fp_solution is not None:
            if Path(self.fp_solution).exists():
                self._solution = SMSNetwork(self.fp_solution)
                if unstack and _has_stacks(self._solution):
                    self._solution = self._solution.unstack()
            else:
                raise FileNotFoundError(
                    f"solution file {self.fp_solution} does not exist."
                )
        else:
            self._solution = None
        self._solution_time = time.time() - start_solution_time
        self._total_time = time.time() - start_time

        return self

    def is_available(self):
        """
        Check if the SMS++ tool is available in the PATH.

        Parameters
        ----------
        shell : bool, optional
            Whether to execute the command through the shell. Defaults to False.

        Returns
        -------
        bool
            True if the tool is available, False otherwise.
        """
        try:
            proc = subprocess.run(
                [self._solver_path, self._help_option],
                check=False,
                shell=self._shell,
                capture_output=True,
            )
            return proc.returncode == 0
        except FileNotFoundError:
            return False
        except Exception as e:  # noqa: BLE001
            logger.warning(f"Error checking availability of {self._solver_path}: {e}")
            return False

    def _parse_compute_time(self):
        res = re.search(
            r"^Elapsed time:\s*(\d+(?:\.\d*)?(?:[eE][+-]?\d+)?)\s+s\s*$",
            self._log,
            re.MULTILINE,
        )
        self._compute_time = float(res.group(1)) if res else np.nan

    def parse_solver_log(self):
        """
        Check the output of the Solver.
        It will extract the status, upper bound, lower bound, objective value,
        and elapsed time from the log.

        Parameters
        ----------
        log : str
            The path to the solution file.
        """
        if self._log is None:
            raise ValueError("Optimization was not launched.")

        self._parse_compute_time()

        res = re.search("Status = (.*)\n", self._log)

        if not res:  # if success not found
            self._status = "Failed"
            self._status_code = None
            self._objective_value = np.nan
            self._lower_bound = np.nan
            self._upper_bound = np.nan
            return

        smspp_status = res.group(1).replace("\r", "")
        self._status = smspp_status
        self._status_code = _status_code_of(smspp_status)

        res = re.search("Upper bound = (.*)\n", self._log)
        ub = float(res.group(1).replace("\r", ""))

        res = re.search("Lower bound = (.*)\n", self._log)
        lb = float(res.group(1).replace("\r", ""))

        self._objective_value = ub
        self._lower_bound = lb
        self._upper_bound = ub

    @property
    def status(self):
        return self._status

    @property
    def status_code(self):
        """
        The status the Solver returned, as the number SMS++ prints, or None
        where the log does not carry one.
        """
        return self._status_code

    @property
    def is_optimal(self):
        """
        True where the Solver says it has solved the problem, i.e. where the
        status it returned is kOK: a run that stopped on a time limit or on
        an inexact oracle carries a value, and that value is not an optimum.
        """
        return self._status_code == SMSPP_OK_STATUS

    @property
    def log(self):
        return self._log

    @property
    def objective_value(self):
        return self._objective_value

    @property
    def lower_bound(self):
        return self._lower_bound

    @property
    def upper_bound(self):
        return self._upper_bound

    @property
    def solution(self):
        """
        Returns the solution of the optimization problem.
        This is a placeholder method and should be implemented in derived
        classes if applicable.
        """
        return self._solution

    @property
    def compute_time(self):
        """The elapsed time reported by the solver in seconds, or NaN if absent."""
        return self._compute_time

    @property
    def subprocess_time(self):
        """
        Returns the time taken to run the subprocess in seconds.
        This is a placeholder method and should be implemented in derived
        classes if applicable.
        """
        return self._subprocess_time

    @property
    def solution_time(self):
        """
        Returns the time taken to parse the solution in seconds.
        This is a placeholder method and should be implemented in derived
        classes if applicable.
        """
        return self._solution_time

    @property
    def total_time(self):
        """The total time spent in optimize(), including solution loading, in seconds."""
        return self._total_time


class UCBlockSolver(SMSPPSolverTool):
    """
    Class to interact with the UCBlockSolver tool from SMS++.
    """

    def __init__(
        self,
        solver_path: Path | str = "ucblock_solver",
        fp_network: Path | str | None = None,
        configfile: Path | str | None = None,
        fp_log: Path | str | None = None,
        fp_solution: Path | str | None = None,
        configsolution: Path | str | None = None,
        help_option: str = "-h",
        **kwargs,
    ):
        """
        The arguments of the constructor coincide with the options of SMSPPSolverTool; see the base class for details.
        """
        super().__init__(
            solver_path=solver_path,
            fp_network=fp_network,
            configfile=configfile,
            fp_log=fp_log,
            fp_solution=fp_solution,
            configsolution=configsolution,
            help_option=help_option,
            **kwargs,
        )


class InvestmentBlockTestSolver(SMSPPSolverTool):
    """
    Class to interact with the InvestmentBlockTestSolver tool from SMS++, with executable file "InvestmentBlock_test".
    """

    def __init__(
        self,
        solver_path: Path | str = "InvestmentBlock_test",
        fp_network: Path | str | None = None,
        configfile: Path | str | None = None,
        fp_log: Path | str | None = None,
        fp_solution: Path | str | None = None,
        configsolution: Path | str | None = None,
        help_option: str = "-h",
        **kwargs,
    ):
        """
        The arguments of the constructor coincide with the options of SMSPPSolverTool; see the base class for details.
        """
        super().__init__(
            solver_path=solver_path,
            fp_network=fp_network,
            configfile=configfile,
            fp_log=fp_log,
            fp_solution=fp_solution,
            configsolution=configsolution,
            help_option=help_option,
            **kwargs,
        )
        if "v" not in self._kwargs:
            self._kwargs["v"] = "1"

        logger.warning(
            "InvestmentBlock_test is deprecated in favor of investmentblock_solver, and it will be dropped in the next release."
        )

    def parse_solver_log(
        self,
    ):  # TODO: needs revision to better capture the output
        """
        Check the output of the InvestmentBlockTestSolver.
        It will extract the status, upper bound, lower bound, and objective value from the log.

        Parameters
        ----------
        log : str
            The path to the solution file.
        """
        if self._log is None:
            raise ValueError("Optimization was not launched.")

        self._parse_compute_time()

        # the last one, of the outer Solver: an inner Solver logs its own
        res = re.findall(r"Fi\* = (.*)\n", self._log)

        if not res:  # if success not found
            self._status = "Failed"
            self._status_code = None
            self._objective_value = np.nan
            self._lower_bound = np.nan
            self._upper_bound = np.nan
            return

        self._objective_value = float(res[-1].replace("\r", ""))

        res = re.search("Solver status: (.*)\n", self._log)
        smspp_status = res.group(1).replace("\r", "")
        self._status_code = _status_code_of(smspp_status)

        if self.is_optimal and np.isfinite(self._objective_value):
            self._status = f"Success ({smspp_status})"
        else:
            self._status = f"Failed ({smspp_status})"

        self._lower_bound = np.nan
        self._upper_bound = np.nan


class InvestmentBlockSolver(SMSPPSolverTool):
    """
    Class to interact with the InvestmentBlockSolver tool from SMS++, with executable file "investmentblock_solver".
    """

    def __init__(
        self,
        solver_path: Path | str = "investmentblock_solver",
        fp_network: Path | str | None = None,
        configfile: Path | str | None = None,
        fp_log: Path | str | None = None,
        fp_solution: Path | str | None = None,
        configsolution: Path | str | None = None,
        help_option: str = "-h",
        **kwargs,
    ):
        """
        The arguments of the constructor coincide with the options of SMSPPSolverTool; see the base class for details.
        """
        super().__init__(
            solver_path=solver_path,
            fp_network=fp_network,
            configfile=configfile,
            fp_log=fp_log,
            fp_solution=fp_solution,
            configsolution=configsolution,
            help_option=help_option,
            **kwargs,
        )
        if "v" not in self._kwargs:
            self._kwargs["v"] = "1"
        if "o" not in self._kwargs:  # the tool then prints "Solution value:"
            self._kwargs["o"] = None

    def parse_solver_log(
        self,
    ):  # TODO: needs revision to better capture the output
        """
        Check the output of the InvestmentBlockSolver.
        It will extract the status, upper bound, lower bound, and objective value from the log.

        Parameters
        ----------
        log : str
            The path to the solution file.
        """
        if self._log is None:
            raise ValueError("Optimization was not launched.")

        self._parse_compute_time()

        # get_var_value() of the outer Solver, printed with -o; else the last
        # Fi*, the outer Solver's if it logs: an inner Solver logs its own
        res = re.findall(r"Solution value: (.*)\n", self._log) or re.findall(
            r"Fi\* = (.*)\n", self._log
        )

        if not res:  # if success not found
            self._status = "Failed"
            self._status_code = None
            self._objective_value = np.nan
            self._lower_bound = np.nan
            self._upper_bound = np.nan
            return

        self._objective_value = float(res[-1].replace("\r", ""))

        res = re.search("Solver status: (.*)\n", self._log)
        smspp_status = res.group(1).replace("\r", "")
        self._status_code = _status_code_of(smspp_status)

        if self.is_optimal and np.isfinite(self._objective_value):
            self._status = f"Success ({smspp_status})"
        else:
            self._status = f"Failed ({smspp_status})"

        self._lower_bound = np.nan
        self._upper_bound = np.nan


class InvestmentSolver(SMSPPSolverTool):
    """
    Class to interact with the InvestmentSolver tool from SMS++, with name "investment_solver".
    """

    def __init__(
        self,
        solver_path: Path | str = "investment_solver",
        fp_network: Path | str | None = None,
        configfile: Path | str | None = None,
        fp_log: Path | str | None = None,
        fp_solution: Path | str | None = None,
        configsolution: Path | str | None = None,
        help_option: str = "-h",
        **kwargs,
    ):
        """
        The arguments of the constructor coincide with the options of SMSPPSolverTool; see the base class for details.
        """
        super().__init__(
            solver_path=solver_path,
            fp_network=fp_network,
            configfile=configfile,
            fp_log=fp_log,
            fp_solution=fp_solution,
            configsolution=configsolution,
            help_option=help_option,
            **kwargs,
        )


class SDDPSolver(SMSPPSolverTool):
    """
    Class to interact with the SDDPSolver tool from SMS++, with name "sddp_solver".
    """

    def __init__(
        self,
        solver_path: Path | str = "sddp_solver",
        fp_network: Path | str | None = None,
        configfile: Path | str | None = None,
        fp_log: Path | str | None = None,
        fp_solution: Path | str | None = None,
        configsolution: Path | str | None = None,
        help_option: str = "-h",
        **kwargs,
    ):
        """
        The arguments of the constructor coincide with the options of SMSPPSolverTool; see the base class for details.
        """
        super().__init__(
            solver_path=solver_path,
            fp_network=fp_network,
            configfile=configfile,
            fp_log=fp_log,
            fp_solution=fp_solution,
            configsolution=configsolution,
            help_option=help_option,
            **kwargs,
        )

    def parse_solver_log(
        self,
    ):
        """
        Check the output of the SDDPSolver.
        It will extract the status, upper bound, lower bound, and objective value from the log.

        Parameters
        ----------
        log : str
            The path to the solution file.
        """
        if self._log is None:
            raise ValueError("Optimization was not launched.")

        self._parse_compute_time()

        lower_log = self._log.lower()

        error_inf_or_unb = (
            "error" in lower_log
            or "unbounded" in lower_log
            or "infeasible" in lower_log
        )

        if error_inf_or_unb:  # if success not found
            self._status = "Failed"
            self._status_code = None
            self._objective_value = np.nan
            self._lower_bound = np.nan
            self._upper_bound = np.nan
            return

        log = self._log.replace("\r", "")
        out = re.search(r"Backward value: (.*)\nForward value: (.*)\n(.*)\n", log)
        solve = re.findall(
            r"^Solve \d+: status (-?\d+) .* backward (\S+) forward (\S+)",
            log,
            re.MULTILINE,
        )
        if out is not None:
            self._lower_bound = float(out.group(1))
            self._upper_bound = float(out.group(2))
            smspp_status = out.group(3)
        elif solve:
            # with intLogVerb 0 SDDPSolver prints no value, while sddp_solver
            # always prints a line "Solve k: status ..." for each solve
            smspp_status, backward, forward = solve[-1]
            self._lower_bound = float(backward)
            self._upper_bound = float(forward)
        else:
            self._status = "Failed"
            self._status_code = None
            self._objective_value = np.nan
            self._lower_bound = np.nan
            self._upper_bound = np.nan
            return
        self._objective_value = self._upper_bound
        self._status_code = _status_code_of(smspp_status)

        if self._status_code is None:
            solved = np.isfinite(self._objective_value)
        else:
            solved = self.is_optimal and np.isfinite(self._objective_value)

        if solved:
            self._status = f"Success ({smspp_status})"
        else:
            self._status = f"Failed ({smspp_status})"


class TSSBSolver(SMSPPSolverTool):
    """
    Class to interact with the TSSBSolver tool from SMS++, with name "tssb_solver".
    """

    def __init__(
        self,
        solver_path: Path | str = "tssb_solver",
        fp_network: Path | str | None = None,
        configfile: Path | str | None = None,
        fp_log: Path | str | None = None,
        fp_solution: Path | str | None = None,
        configsolution: Path | str | None = None,
        help_option: str = "-h",
        **kwargs,
    ):
        """
        The arguments of the constructor coincide with the options of SMSPPSolverTool; see the base class for details.
        """
        super().__init__(
            solver_path=solver_path,
            fp_network=fp_network,
            configfile=configfile,
            fp_log=fp_log,
            fp_solution=fp_solution,
            configsolution=configsolution,
            help_option=help_option,
            **kwargs,
        )


class SVMSolver(SMSPPSolverTool):
    """
    Class to interact with the SVMSolver tool from SMS++, with name "svm_solver".

    The tool trains a SVCBlock or a SVRBlock, i.e., it solves its training
    problem, and optionally performs the model selection that surrounds it:
    the option "x" holds out a fraction of the samples, "k" runs a k-fold
    cross-validation, "g" compares the hyper-parameters of a grid, and "s"
    gives the training problem the consensus structure, i.e., the given
    number of chunks tied by consensus constraints, which is what a
    Lagrangian Solver attacks.

    Which formulation of the training problem the abstract representation
    encodes is not part of the data, it is what the BlockConfig says: it is
    therefore chosen with the option "B", while "configfile" is, as usual,
    the BlockSolverConfig.

    When "fp_solution" is given, the trained model is written to it as a
    SVMBlockSolution, i.e., as the multipliers (or the weights, if the model
    comes from a primal) and the bias, and it is read back into "solution".

    Examples
    --------
    Train a model with the ad hoc SMOSolver:

    >>> svm = SVMSolver(
    ...     fp_network="svc.nc4",
    ...     configfile=SMSConfig(template="SVMBlock/SVMSCfg.txt"),
    ... )
    >>> svm.optimize()  # doctest: +SKIP

    Select C by a 5-fold cross-validation:

    >>> svm = SVMSolver(
    ...     fp_network="svc.nc4",
    ...     configfile=SMSConfig(template="SVMBlock/SVMSCfg.txt"),
    ...     k=5,
    ...     g="C=0.1,1,10",
    ... )
    >>> svm.optimize()  # doctest: +SKIP
    """

    def __init__(
        self,
        solver_path: Path | str = "svm_solver",
        fp_network: Path | str | None = None,
        configfile: Path | str | None = None,
        fp_log: Path | str | None = None,
        fp_solution: Path | str | None = None,
        configsolution: Path | str | None = None,
        help_option: str = "-h",
        **kwargs,
    ):
        """
        The arguments of the constructor coincide with the options of SMSPPSolverTool; see the base class for details.
        """
        super().__init__(
            solver_path=solver_path,
            fp_network=fp_network,
            configfile=configfile,
            fp_log=fp_log,
            fp_solution=fp_solution,
            configsolution=configsolution,
            help_option=help_option,
            **kwargs,
        )
        self._score_name = None
        self._training_score = np.nan
        self._scores = []
        self._best_score = np.nan
        self._best_params = {}

    def parse_solver_log(self):
        """
        Check the output of the SVMSolver.
        Besides the status and the bounds of the training problem, which are
        reported as by any other tool, it extracts the score of the trained
        model and, when a model selection was asked for, the score of each
        point of the grid and the best one.
        """
        super().parse_solver_log()

        res = re.search(r"training problem: (.*)\n", self._log)
        if res:
            self._objective_value = float(res.group(1).replace("\r", ""))

        # the score is the accuracy of a classifier and the coefficient of
        # determination of a regressor, in both cases the larger the better
        res = re.search(r"training (accuracy|R2): (.*)\n", self._log)
        if res:
            self._score_name = res.group(1)
            self._training_score = float(res.group(2).replace("\r", ""))

        # a point of the grid: its average score, the score of each split and
        # the hyper-parameters it stands for, the last two being optional
        self._scores = []
        for name, score, splits, params in re.findall(
            r"^ {2}(accuracy|R2) = (\S+)(?:  \[([^\]]*)\])?(?:  ~  (.*?))?\s*$",
            self._log,
            re.MULTILINE,
        ):
            self._score_name = name
            self._scores.append(
                {
                    "score": float(score),
                    "scores": [float(s) for s in splits.split()],
                    "params": _parse_svm_params(params),
                }
            )

        res = re.search(r"best: (?:accuracy|R2) = (\S+)  ~  (.*)\n", self._log)
        if res:
            self._best_score = float(res.group(1))
            self._best_params = _parse_svm_params(res.group(2))
        elif len(self._scores) == 1:  # a single point is the best one
            self._best_score = self._scores[0]["score"]
            self._best_params = self._scores[0]["params"]

        # a run that only selects a model solves no training problem of its
        # own, and therefore reports no status: it succeeded if it scored
        if (self._status == "Failed") and self._scores:
            self._status = "Success"

    @property
    def score_name(self):
        """
        Returns the name of the score, "accuracy" for a classification
        problem and "R2" for a regression one.
        """
        return self._score_name

    @property
    def training_score(self):
        """
        Returns the score of the trained model on the samples it was trained
        on, which is only available when no model selection was asked for.
        """
        return self._training_score

    @property
    def scores(self):
        """
        Returns the score of each point of the grid, as a list of dictionaries
        with the average score, the score of each split and the
        hyper-parameters of the point.
        """
        return self._scores

    @property
    def best_score(self):
        """
        Returns the best score of the model selection.
        """
        return self._best_score

    @property
    def best_params(self):
        """
        Returns the hyper-parameters of the best point of the grid.
        """
        return self._best_params


def _parse_svm_params(spec):
    """
    Parse the hyper-parameters of a point of the grid, as the SVMSolver
    reports them, i.e., as "C = 0.1, gamma = 2".

    Parameters
    ----------
    spec : str
        The hyper-parameters of the point.

    Returns
    -------
    dict
        The value of each hyper-parameter of the point.
    """
    if not spec:
        return {}

    return {
        name.strip(): float(value)
        for name, value in (p.split("=") for p in spec.split(",") if "=" in p)
    }


def is_smspp_installed(solvers: list[SMSPPSolverTool] | None = None) -> bool:
    """
    Check if SMS++ is installed by verifying that the specified solver executables
    can be found in the PATH.

    Parameters
    ----------
    solvers : list[type[SMSPPSolverTool]], optional
        List of solver classes to check. Defaults to [UCBlockSolver].
        Available solvers: UCBlockSolver, InvestmentBlockTestSolver,
        InvestmentBlockSolver, SDDPSolver, TSSBSolver, SVMSolver.

    Returns
    -------
    bool
        True if all specified SMS++ solvers are installed, False otherwise.

    Examples
    --------
    >>> import pysmspp
    >>> if pysmspp.is_smspp_installed():
    ...     print("SMS++ is installed and available")
    ... else:
    ...     print("SMS++ is not available")

    >>> # Check multiple solvers
    >>> if pysmspp.is_smspp_installed([pysmspp.UCBlockSolver, pysmspp.InvestmentBlockTestSolver]):
    ...     print("Both solvers are available")
    """
    # Check if all specified solvers are available
    if solvers is None:
        solvers = [UCBlockSolver()]
    return all(solver.is_available() for solver in solvers)
