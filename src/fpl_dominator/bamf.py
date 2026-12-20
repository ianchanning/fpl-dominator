import os
import re
import shutil
import subprocess
import sys
from glob import glob

import click

from .audit_player_names_v3 import audit_player_name_resolution_v3
from .audit_realities import audit_team_name_realities
from .commander import run_the_gauntlet
from .dashboard_export import export_dashboard_data
from .enrich_with_insight import enrich_with_insight
from .forge_cauldron import forge_cauldron
from .grand_synthesis import perform_grand_synthesis
from .process_fixtures_html import create_fixture_csv_from_html
from .process_players_html import process_players_for_gameweek  # NEW IMPORT
from .process_prior_season_html import parse_prior_season_html
from .process_set_pieces_html import (
    generate_empirical_set_pieces_csv,
    parse_set_pieces_html,
)
from .scenario_forge import (
    generate_cartesian_matrix,
    generate_form_comparison_matrix,
    generate_gradient_matrix,
    run_scenario_matrix,
)
from .update_prices import reconcile_timeline
from .wildcard_evaluator import calculate_squad_divergence

# We'll need a new function for our scenario runner, let's pretend it exists
# from .scenario_chimera import run_a_what_if_scenario

# --- UTILS ---


def get_latest_gw():
    """Returns the most recently modified gwX directory."""
    dirs = [d for d in glob("gw*") if os.path.isdir(d)]
    if not dirs:
        return None
    # Sort by numeric value if possible, else by modification time
    try:

        def extract_gw_num(d):
            match = re.search(r"\d+", d)
            return int(match.group()) if match else 0

        dirs.sort(key=extract_gw_num, reverse=True)
    except (AttributeError, ValueError, IndexError):
        dirs.sort(key=os.path.getmtime, reverse=True)
    return dirs[0]


# --- THE ARTIFICER'S FORGE: OUR CUSTOM HELP CLASS ---

# First, define the glorious ASCII art. Use a raw string for simplicity.
BAMF_ART = r"""
██████╗  █████╗ ███╗   ███╗███████╗
██╔══██╗██╔══██╗████╗ ████║██╔════╝
██████╔╝███████║██╔████╔██║███████╗
██╔══██╗██╔══██║██║╚██╔╝██║██╔════╝  
██████╔╝██║  ██║██║ ╚═╝ ██║██║
╚═════╝ ╚═╝  ╚═╝╚═╝     ╚═╝╚═╝
"""

# Refined rainbow - muted, sophisticated pastel spectrum
REFINED_RAINBOW = [
    (228, 160, 160),  # Dusty rose
    (235, 195, 148),  # Soft peach
    (215, 218, 160),  # Sage yellow
    (168, 208, 180),  # Muted mint
    (158, 188, 218),  # Soft sky blue
    (188, 170, 210),  # Gentle lavender
]


class RefinedRainbowHelpGroup(click.Group):
    def format_help(self, ctx, formatter):
        """
        Sophisticated muted rainbow gradient - elegant pastel spectrum.
        """
        art_lines = BAMF_ART.strip("\n").split("\n")

        for i, line in enumerate(art_lines):
            r, g, b = REFINED_RAINBOW[i % len(REFINED_RAINBOW)]
            formatter.write(f"\033[38;2;{r};{g};{b}m{line}\033[0m")
            formatter.write("\n")

        formatter.write("\n")
        super().format_help(ctx, formatter)


# Elegant grey-blue sophisticated version
GREY_BLUE_ELEGANCE = [
    (176, 196, 222),  # Light steel blue
    (158, 188, 218),  # Muted sky
    (140, 180, 214),  # Soft denim
    (122, 172, 210),  # Steel wash
    (104, 164, 206),  # Cool grey-blue
    (95, 158, 200),  # Refined slate-blue
]


class ElegantArtHelpGroup(click.Group):
    def format_help(self, ctx, formatter):
        """
        Sophisticated grey-blue gradient with refined elegance.
        """
        art_lines = BAMF_ART.strip("\n").split("\n")

        for i, line in enumerate(art_lines):
            r, g, b = GREY_BLUE_ELEGANCE[i % len(GREY_BLUE_ELEGANCE)]
            formatter.write(f"\033[38;2;{r};{g};{b}m{line}\033[0m")
            formatter.write("\n")

        formatter.write("\n")
        super().format_help(ctx, formatter)


# --- END OF THE ARTIFICER'S FORGE ---


# NOW, WEAPONIZE IT.
# Instead of @click.group(), we use our custom class with the 'cls' argument.
@click.command(cls=RefinedRainbowHelpGroup)
def bamf():
    """
    BAMF DOMINATOR v3.0

    The master command deck for the FPL Dominator project.
    From here, you command the Chimera and all its subsystems.
    """
    pass


@bamf.command()
# <<< UPGRADE 1: Input validation. This command will now fail
# gracefully if the dir doesn't exist.
@click.argument(
    "gameweek_dir",
    type=click.Path(exists=True, file_okay=False, dir_okay=True, readable=True),
)
def run_gauntlet(gameweek_dir):
    """
    Runs the entire data-to-squad pipeline for a given gameweek.

    This is the primary command to forge the weekly prophecy.

    GAMEWEEK_DIR: The target gameweek directory (e.g., 'gw11').
    """
    click.secho(
        f"+++ Invoking the Commander for {gameweek_dir.upper()} +++",
        fg="magenta",
        bold=True,
    )
    run_the_gauntlet(gameweek_dir)
    click.secho(
        "+++ Gauntlet run complete. The prophecy is forged and scribed. +++",
        fg="green",
        bold=True,
    )


@bamf.command()
@click.argument(
    "gameweek_dir",
    type=click.Path(exists=True, file_okay=False, dir_okay=True, readable=True),
)
def process_fixtures(gameweek_dir):
    """
    Processes HTML fixture files for a gameweek and creates the fixtures.csv.
    """
    click.secho(
        f"--- Processing HTML Fixtures for {gameweek_dir.upper()} ---",
        fg="green",
        bold=True,
    )
    create_fixture_csv_from_html(gameweek_dir)
    click.secho(
        f"--- HTML Fixture Processing Complete for {gameweek_dir.upper()} ---",
        fg="green",
    )


@bamf.command()
@click.argument(
    "gameweek_dir",
    type=click.Path(exists=True, file_okay=False, dir_okay=True, readable=True),
)
def process_players(gameweek_dir):
    """
    Processes FPL player HTML files for a gameweek and creates the position CSVs.
    """
    click.secho(
        f"--- Processing FPL Player HTML for {gameweek_dir.upper()} ---",
        fg="green",
        bold=True,
    )
    process_players_for_gameweek(gameweek_dir)
    click.secho(
        f"--- FPL Player HTML Processing Complete for {gameweek_dir.upper()} ---",
        fg="green",
    )


@bamf.command(name="process-prior-season")
@click.option(
    "--html",
    "-h",
    default="archive/2025-26/fpl_player_stats.html",
    show_default=True,
    help="Path to prior season full statistics HTML file.",
)
@click.option(
    "--output",
    "-o",
    default="archive/2025-26/fpl_player_stats_2025_26.csv",
    show_default=True,
    help="Target path for output CSV.",
)
def process_prior_season(html, output):
    """
    Parses prior season full aggregate HTML dump and builds historical baseline CSV.
    """
    click.secho(f"--- Processing Prior Season HTML: {html} ---", fg="cyan", bold=True)
    df = parse_prior_season_html(html, output)
    click.secho(
        f"--- Successfully forged {len(df)} player prior season "
        f"records at '{output}' ---",
        fg="green",
        bold=True,
    )


@bamf.command()
@click.option(
    "--html",
    "-h",
    default="archive/2025-26/set_pieces.html",
    show_default=True,
    help="Path to set pieces HTML dump.",
)
@click.option(
    "--output",
    "-o",
    default="set_pieces.csv",
    show_default=True,
    help="Target path for ranked set pieces CSV.",
)
@click.option(
    "--detailed-output",
    "-d",
    default="archive/2025-26/set_pieces_detailed_2025_26.csv",
    show_default=True,
    help="Target path for detailed player-level set pieces CSV.",
)
def process_set_pieces(html, output, detailed_output):
    """
    Parses full-season set pieces HTML dump and derives empirical taker rankings.
    """
    click.secho(f"--- Processing Set Pieces HTML: {html} ---", fg="cyan", bold=True)
    df = parse_set_pieces_html(html)
    result_df = generate_empirical_set_pieces_csv(df, output, detailed_output)
    click.secho(
        f"--- Successfully forged empirical set piece matrix for "
        f"{len(result_df)} clubs at '{output}' ---",
        fg="green",
        bold=True,
    )


def get_clipboard_content() -> str:
    """Defensively fetches clipboard content across X11 (xclip), Wayland
    (wl-paste), and fallback utilities."""
    commands = [
        ["xclip", "-selection", "clipboard", "-o"],
        ["wl-paste"],
        ["xsel", "--clipboard", "--output"],
        ["pbpaste"],
    ]
    for cmd in commands:
        try:
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode == 0 and res.stdout.strip():
                return res.stdout.strip()
        except (FileNotFoundError, PermissionError):
            continue
        except Exception:
            continue

    raise RuntimeError(
        "No clipboard utility found or clipboard buffer is empty!\n"
        "Please copy table HTML to clipboard and ensure xclip or "
        "wl-clipboard is installed:\n"
        "  sudo apt update && sudo apt install -y xclip wl-clipboard"
    )


@bamf.command()
@click.argument(
    "target",
    type=click.Choice(
        [
            "fix",
            "fix-a",
            "fix-d",
            "gkp",
            "gkp2",
            "def",
            "def2",
            "mid",
            "mid2",
            "fwd",
            "fwd2",
            "squad",
        ]
    ),
)
def rip(target):
    """
    Rips clipboard content to a specific HTML file in the latest GW directory.

    Since FPL market data is ephemeral and only reflects the current live state,
    this command automatically targets the most recently initialized gameweek vault.
    """
    gw_dir = get_latest_gw()
    if not gw_dir:
        click.secho(
            "Error: No gameweek directory found. Run 'bamf init' first.",
            fg="red",
            err=True,
        )
        return

    mapping = {
        "fix": "fixtures_5w.html",
        "fix-a": "fixtures_attack_5w.html",
        "fix-d": "fixtures_defence_5w.html",
        "gkp": "goalkeepers.html",
        "gkp2": "goalkeepers_2.html",
        "def": "defenders.html",
        "def2": "defenders_2.html",
        "mid": "midfielders.html",
        "mid2": "midfielders_2.html",
        "fwd": "forwards.html",
        "fwd2": "forwards_2.html",
        "squad": "squad.html",
    }

    filename = mapping[target]
    filepath = os.path.join(gw_dir, filename)

    click.echo(f"Ripping clipboard to {filepath}...")

    try:
        content = get_clipboard_content()
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

        click.secho(
            f"Successfully ripped {len(content)} characters to {filepath}", fg="green"
        )
    except Exception as e:
        click.secho(f"Failed to rip: {e}", fg="red", err=True)


@bamf.command(name="fetch")
@click.argument("gameweek_dir", required=False)
@click.option(
    "--headless/--headed",
    default=True,
    help="Run browser in headless (default) or headed visual mode.",
)
@click.option(
    "--precheck/--no-precheck",
    default=False,
    help="Execute POM pre-check probe before harvesting data.",
)
def fetch(gameweek_dir, headless, precheck):
    """
    Automated Headless Ingestion via Playwright (RFC-012).

    Logs into FPL and FFS, harvests all 12 raw HTML tables,
    verifies them against the Vault Contract, and promotes them.
    """
    from fpl_dominator.ingest_playwright import execute_headless_ingestion

    target_gw = gameweek_dir or get_latest_gw()
    if not target_gw:
        click.secho(
            "Error: No gameweek directory specified or found. Run 'bamf init' first.",
            fg="red",
            err=True,
        )
        return

    if precheck:
        from fpl_dominator.pom import run_pom_precheck

        report = run_pom_precheck(headless=headless)
        report.render_cli()
        if not report.is_valid:
            click.secho(
                "[!] POM pre-check failed with critical locator drift. Aborting fetch.",
                fg="red",
                err=True,
            )
            sys.exit(1)

    execute_headless_ingestion(target_gw, headless=headless)


@bamf.command(name="precheck")
@click.option(
    "--headless/--headed",
    default=True,
    help="Run browser in headless (default) or headed visual mode.",
)
@click.option("--fpl-only", is_flag=True, help="Only probe Premier League portal.")
@click.option(
    "--ffs-only", is_flag=True, help="Only probe Fantasy Football Scout portal."
)
def precheck(headless, fpl_only, ffs_only):
    """
    Executes a Page Object Model (POM) pre-flight probe against FPL and FFS.

    Verifies selector health and DOM contract adherence to detect upstream
    frontend changes before initiating full gameweek data harvest.
    """
    from fpl_dominator.pom import run_pom_precheck

    check_fpl = not ffs_only
    check_ffs = not fpl_only

    report = run_pom_precheck(
        headless=headless,
        check_fpl=check_fpl,
        check_ffs=check_ffs,
    )
    report.render_cli()
    if not report.is_valid:
        sys.exit(1)


@bamf.command()
@click.argument(
    "gameweek_dir",
    type=click.Path(exists=True, file_okay=False, dir_okay=True, readable=True),
)
def finalize(gameweek_dir):
    """
    Executes the full ritual from ripped HTML to final prophecy.
    """
    click.secho(
        f"=== FINALIZING {gameweek_dir.upper()} RITUAL ===", fg="cyan", bold=True
    )

    click.echo("\n[1/8] Ingesting HTML Data...")
    create_fixture_csv_from_html(gameweek_dir)
    process_players_for_gameweek(gameweek_dir)

    click.echo("\n[2/8] Aligning Price Reality...")
    reconcile_timeline(gameweek_dir)

    click.echo("\n[3/8] Forging the Data Cauldron...")
    forge_cauldron(gameweek_dir)

    click.echo("\n[4/8] Prophetic Enrichment...")
    enrich_with_insight(gameweek_dir)

    click.echo("\n[5/8] Grand Synthesis...")
    perform_grand_synthesis(gameweek_dir)

    click.echo("\n[6/8] Auditing Reality...")
    audit_team_name_realities(gameweek_dir)

    click.echo("\n[7/8] Auditing Player Resolution...")
    audit_player_name_resolution_v3(gameweek_dir)

    click.echo("\n[8/8] Unleashing the Chimera...")
    run_the_gauntlet(gameweek_dir)

    click.secho(
        f"\n=== {gameweek_dir.upper()} PROPHECY FORGED ===", fg="green", bold=True
    )


@bamf.command()
@click.argument("gameweek_dir", type=click.Path(file_okay=False, dir_okay=True))
def init(gameweek_dir):
    """Creates a new gameweek vault with empty data files."""
    if os.path.exists(gameweek_dir):
        # <<< UPGRADE 2: Idiomatic error handling. Cleaner and more robust.
        click.secho(
            f"Error: Directory '{gameweek_dir}' already exists. Aborting.",
            fg="red",
            err=True,
        )
        raise click.Abort()

    click.echo(f"Creating new gameweek vault at '{gameweek_dir}'...")
    os.makedirs(gameweek_dir)

    # ... (rest of file creation logic is perfect, no changes needed) ...
    files_to_create = {
        "goalkeepers.csv": "Surname,Team,Position,Price,TP,Status",
        "defenders.csv": "Surname,Team,Position,Price,TP,Status",
        "midfielders.csv": "Surname,Team,Position,Price,TP,Status",
        "forwards.csv": "Surname,Team,Position,Price,TP,Status",
        "fixtures.csv": "Team,Opponent,Venue,FDR",
        "squad.csv": "Surname,Team,Position,CP,SP,PP,Status",
        "fixtures_5w.html": "",
        "fixtures_attack_5w.html": "",
        "fixtures_defence_5w.html": "",
    }
    for filename, header in files_to_create.items():
        filepath = os.path.join(gameweek_dir, filename)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(header + "\n")
        click.echo(f" - Created {filepath}")
    click.secho(
        f"Success! New vault '{gameweek_dir}' created and ready for data.", fg="green"
    )


@bamf.command(name="archive-season")
@click.argument("season_tag")
def archive_season(season_tag):
    """
    Archives all active gameweek vaults and season artifacts into archive/<season_tag>/.

    Example:
        bamf archive-season 2025-26
    """
    archive_dir = os.path.join("archive", season_tag)
    os.makedirs(archive_dir, exist_ok=True)

    gw_dirs = [d for d in glob("gw*") if os.path.isdir(d)]
    if not gw_dirs:
        click.secho("No active gameweek directories found to archive.", fg="yellow")
        return

    # Sort numerically before moving for deterministic execution
    def extract_gw_num(d):
        match = re.search(r"\d+", d)
        return int(match.group()) if match else 0

    gw_dirs.sort(key=extract_gw_num)

    for d in gw_dirs:
        dest = os.path.join(archive_dir, d)
        if os.path.exists(dest):
            click.secho(
                f"Warning: Destination '{dest}' already exists. Skipping.", fg="yellow"
            )
            continue
        shutil.move(d, dest)
        click.echo(f" - Archived {d} -> {dest}")

    click.secho(
        f"\nSuccess! Archived {len(gw_dirs)} gameweek vaults into '{archive_dir}'.",
        fg="green",
        bold=True,
    )


# --- NEW COMMAND: The Scenario Engine ---
@bamf.command()
# <<< UPGRADE 3: This is the real magic. 'multiple=True' is a game-changer.
@click.argument(
    "gameweek_dir",
    type=click.Path(exists=True, file_okay=False, dir_okay=True, readable=True),
)
@click.option(
    "--include",
    "-i",
    multiple=True,
    help="Force a player into the squad. Can use multiple times.",
)
@click.option(
    "--exclude",
    "-e",
    multiple=True,
    help="Exclude a player from the squad. Can use multiple times.",
)
def run_scenario(gameweek_dir, include, exclude):
    """Runs a 'what-if' simulation with player constraints."""
    click.secho(
        f"--- Running What-If Scenario for {gameweek_dir.upper()} ---",
        fg="yellow",
        bold=True,
    )

    if not include and not exclude:
        click.secho(
            "Warning: No constraints provided. This will run like a normal gauntlet.",
            fg="yellow",
        )
        run_the_gauntlet(gameweek_dir)  # Or just run the solver part
        return

    click.echo("Constraints:")
    for p in include:
        click.secho(f"  [FORCE INCLUDE] {p}", fg="green")
    for p in exclude:
        click.secho(f"  [FORCE EXCLUDE] {p}", fg="red")

    click.echo("Invoking the Scenario Chimera...")
    # Here you would call a modified solver function that accepts these lists
    # run_a_what_if_scenario(gameweek_dir, list(include), list(exclude))
    click.secho("--- Scenario complete. ---", fg="yellow", bold=True)


# --- WILDCARD EVALUATION ENGINE (RFC-004) ---
@bamf.command(name="evaluate-wildcard")
@click.argument(
    "gameweek_dir",
    type=click.Path(exists=True, file_okay=False, dir_okay=True, readable=True),
)
def evaluate_wildcard(gameweek_dir):
    """
    Evaluates Wildcard trigger timing using 3-Path Gauntlet & "
    "American Option model (RFC-004).
    """
    click.secho(
        f"\n=== EVALUATING WILDCARD TRIGGER FOR {gameweek_dir.upper()} ===",
        fg="cyan",
        bold=True,
    )
    res = calculate_squad_divergence(gameweek_dir)

    click.echo(f"\n--- SQUAD DIVERGENCE ANALYSIS (GW{res['gameweek']}) ---")
    click.echo(
        f"Current Squad Projected Starting XI (5-GW):  "
        f"{res['projected_pts_current_5gw']:.1f} pts "
        f"(Score: {res['current_xi_score']:.3f})"
    )
    click.echo(
        f"Global Optimal Starting XI (5-GW):           "
        f"{res['projected_pts_optimal_5gw']:.1f} pts "
        f"(Score: {res['optimal_xi_score']:.3f})"
    )
    click.secho(
        f"Point Divergence Gap:                        +{res['pts_divergence']:.1f} "
        "pts",
        fg="yellow",
        bold=True,
    )
    click.echo(
        f"Squad Transfer Distance:                     {res['transfers_needed']} "
        "transfers needed to align with optimum"
    )
    click.echo(
        f"Core Retained Assets:                        "
        f"{', '.join(res['players_to_keep']).upper()}"
    )

    click.echo("\n--- 3-PATH GAUNTLET TRAJECTORY (5-GW HORIZON) ---")
    click.echo(
        f"  [Path A] Status Quo (Free Transfers only):     {res['path_a_pts']:.1f} pts"
    )
    click.echo(
        f"  [Path B] Manual Migration (Hits capped -12):  {res['path_b_pts']:.1f} pts"
    )
    click.secho(
        f"  [Path C] Wildcard Reset (Instant Optimum):     {res['path_c_pts']:.1f} pts",
        fg="magenta",
        bold=True,
    )

    click.echo("\n--- FINANCIAL OPTION EVALUATION (RFC-004) ---")
    click.echo(
        f"Net Wildcard Advantage:                      +{res['wc_advantage']:.1f} pts"
    )
    click.echo(
        f"Time-Decay Exercise Threshold:               {res['threshold_pts']:.1f} pts"
    )

    if res["should_trigger"]:
        click.secho(
            "\n>>> RECOMMENDATION: [FIRE WILDCARD] - "
            "Divergence exceeds option time value threshold!",
            fg="green",
            bold=True,
        )
    else:
        click.secho(
            f"\n>>> RECOMMENDATION: [HOLD WILDCARD] - Time value "
            f"({res['threshold_pts']:.1f} pts) > Advantage "
            f"({res['wc_advantage']:.1f} pts).",
            fg="yellow",
            bold=True,
        )
        click.secho(
            "    Strategy: Bank early price equity (RFC-007) and "
            "await Bayesian prior stabilization (RFC-005).",
            fg="cyan",
        )


def parse_float_list(val, default):
    """Parses a comma-separated string of float values, e.g. '0.4,0.6,0.8'."""
    if not val or not str(val).strip():
        return default
    cleaned = (
        str(val).replace("[", "").replace("]", "").replace("(", "").replace(")", "")
    )
    try:
        return [float(p.strip()) for p in cleaned.split(",") if p.strip()]
    except ValueError as e:
        raise click.BadParameter(f"Expected comma-separated numbers, got '{val}': {e}")


def parse_param_range(val, default_range):
    """Parses parameter range string, e.g. '1.0,0.0' or '0.1,0.5'."""
    if not val or not str(val).strip():
        return default_range
    cleaned = (
        str(val).replace("[", "").replace("]", "").replace("(", "").replace(")", "")
    )
    parts = [p.strip() for p in cleaned.split(",") if p.strip()]
    if len(parts) != 2:
        raise click.BadParameter(
            f"param-range must contain exactly two values (start,end), got '{val}'"
        )
    try:
        return float(parts[0]), float(parts[1])
    except ValueError as e:
        raise click.BadParameter(f"Invalid numbers in param-range '{val}': {e}")


# --- SCENARIO FORGE & TEMPORAL GRADIENTS (RFC-008 / RFC-009) ---
@bamf.command(name="forge")
@click.argument("gameweek_dir", required=False)
@click.option(
    "--model",
    "-m",
    type=click.Choice(["exponential", "linear", "step", "flat"], case_sensitive=False),
    default="exponential",
    show_default=True,
    help="Decay model archetype (exponential, linear, step, flat).",
)
@click.option(
    "--param-range",
    "-p",
    type=str,
    default=None,
    help="Parameter range for gradient interpolation (e.g. '1.0,0.0').",
)
@click.option(
    "--steps",
    "-s",
    default=5,
    type=int,
    show_default=True,
    help="Number of decay gradient scenarios to evaluate (must be >= 2).",
)
@click.option(
    "--matrix",
    is_flag=True,
    default=False,
    help="Enable Cartesian grid search (decay_rates x form_weights).",
)
@click.option(
    "--decay-rates",
    type=str,
    default="0.4,0.6,0.8",
    show_default=True,
    help="Comma-separated decay rates for Cartesian matrix exploration.",
)
@click.option(
    "--form-weights",
    type=str,
    default="0.04,0.08,0.12",
    show_default=True,
    help="Comma-separated form factor weights for Cartesian exploration.",
)
@click.option(
    "--compare-form",
    is_flag=True,
    default=False,
    help="Compare raw form vs retrospective form to detect Form Frauds (RFC-011).",
)
@click.option(
    "--diff-first/--full",
    default=True,
    show_default=True,
    help="Filter unchanging bench players and highlight starting alterations.",
)
@click.option(
    "--color/--no-color",
    default=True,
    show_default=True,
    help="Enable ANSI rainbow color styling in terminal output.",
)
def forge(
    gameweek_dir,
    model,
    param_range,
    steps,
    matrix,
    decay_rates,
    form_weights,
    compare_form,
    diff_first,
    color,
):
    """Executes Scenario Forge and Temporal Gradient analysis (RFC-008 & RFC-009).

    Explores sensitivity and survival curves across functional parameterizations.
    """
    target_gw = gameweek_dir if gameweek_dir else get_latest_gw()
    if not target_gw:
        click.secho(
            "Error: No gameweek directory specified and none found.",
            fg="red",
            bold=True,
        )
        return

    if not os.path.isdir(target_gw):
        click.secho(
            f"Error: Gameweek directory '{target_gw}' not found.",
            fg="red",
            bold=True,
        )
        return

    click.secho(
        f"\n{'=' * 20} THE SCENARIO FORGE ({target_gw.upper()}) {'=' * 20}",
        fg="cyan",
        bold=True,
    )

    clean_model = model.strip().lower()

    if compare_form:
        click.secho(
            "[*] Executing RFC-011 Retrospective Lens Comparison: "
            "RAW_FORM vs RETRO_LENS...",
            fg="yellow",
        )
        scenarios = generate_form_comparison_matrix(
            decay_rate=0.6,
            form_factor_weight=None,
            model_type=clean_model,
            horizon=5,
        )
    elif matrix:
        rates = parse_float_list(decay_rates, default=[0.4, 0.6, 0.8])
        f_weights = parse_float_list(form_weights, default=[0.04, 0.08, 0.12])
        click.secho(
            f"[*] Executing Cartesian Matrix Exploration: "
            f"rates={rates} x form_weights={f_weights} "
            f"({len(rates) * len(f_weights)} solves)...",
            fg="yellow",
        )
        scenarios = generate_cartesian_matrix(
            decay_rates=rates,
            form_factor_weights=f_weights,
            model_type=clean_model,
            horizon=5,
        )
    else:
        if clean_model in ("exponential", "exp"):
            default_range = (0.0, 1.0)
        elif clean_model in ("linear", "lin"):
            default_range = (0.5, 0.1)
        elif clean_model in ("step", "horizon"):
            default_range = (1.0, 5.0)
        else:
            default_range = (1.0, 1.0)

        start_val, end_val = parse_param_range(param_range, default_range)
        click.secho(
            f"[*] Executing Single-Axis Gradient Analysis: "
            f"model={clean_model.upper()}, range=[{start_val}, {end_val}], "
            f"steps={steps}...",
            fg="yellow",
        )
        scenarios = generate_gradient_matrix(
            model_type=clean_model,
            start=start_val,
            end=end_val,
            steps=steps,
            horizon=5,
        )

    report = run_scenario_matrix(
        gameweek_dir=target_gw,
        scenarios=scenarios,
        write_report=True,
        suppress_static_bench=diff_first,
        highlight_divergence=True,
    )

    click.echo(
        "\n"
        + report.to_terminal(
            suppress_static_bench=diff_first,
            highlight_divergence=True,
            color=color,
        )
    )

    click.secho(
        f"\n[+] Detailed Scenario Forge report written to "
        f"'{target_gw}/scenario_forge.md'",
        fg="green",
        bold=True,
    )


@bamf.command(name="dashboard")
@click.option(
    "--out",
    default=None,
    help="Output directory for normalized CSV tables (defaults to dashboard/sources/fpl).",
)
@click.option(
    "--build",
    "run_build",
    is_flag=True,
    default=False,
    help="Also run 'npm run sources && npm run build' inside dashboard/.",
)
@click.option(
    "--dev",
    "run_dev",
    is_flag=True,
    default=False,
    help="Also run 'npm run sources && npm run dev' inside dashboard/.",
)
@click.option(
    "--preview",
    "run_preview",
    is_flag=True,
    default=False,
    help="Build static bundle and serve fast production preview locally.",
)
def dashboard(out, run_build, run_dev, run_preview):
    """Exports normalized analytics tables for the Evidence.dev + DuckDB dashboard."""
    click.secho(
        "\n=== FORGING BAMF EVIDENCE + DUCKDB DASHBOARD DATA ===",
        fg="cyan",
        bold=True,
    )
    res = export_dashboard_data(repo_root=".", output_dir=out)
    click.secho(
        f"[+] Exported {len(res.gameweeks)} gameweeks (GW{res.gameweeks[0]}..GW{res.latest_gw}) "
        f"to '{res.output_dir}'",
        fg="green",
        bold=True,
    )
    for table_name, count in sorted(res.row_counts.items()):
        click.echo(f"    - {table_name:<22} {count:>6} rows")

    if run_build or run_dev or run_preview:
        dash_dir = "dashboard"
        if not os.path.isdir(dash_dir):
            click.secho("Error: 'dashboard/' directory not found.", fg="red", err=True)
            sys.exit(1)
        subprocess.run(["npm", "run", "sources"], cwd=dash_dir, check=True)
        if run_build:
            subprocess.run(["npm", "run", "build"], cwd=dash_dir, check=True)
        elif run_preview:
            subprocess.run(["npm", "run", "build"], cwd=dash_dir, check=True)
            subprocess.run(["npm", "run", "preview"], cwd=dash_dir, check=True)
        elif run_dev:
            subprocess.run(["npm", "run", "dev"], cwd=dash_dir, check=True)


# --- Audit Command Group (Perfect as is, but let's add validation) ---
@bamf.group()
def audit():
    """Audits the integrity and consistency of the data."""
    pass


@audit.command()
@click.argument(
    "gameweek_dir",
    type=click.Path(exists=True, file_okay=False, dir_okay=True, readable=True),
)
def teams(gameweek_dir):
    """Audits team name consistency."""
    click.secho(
        f"--- Auditing Team Name Realities for {gameweek_dir.upper()} ---", fg="cyan"
    )
    audit_team_name_realities(gameweek_dir)
    click.secho("--- Team Audit Complete ---", fg="cyan")


@audit.command()
@click.argument(
    "gameweek_dir",
    type=click.Path(exists=True, file_okay=False, dir_okay=True, readable=True),
)
def players(gameweek_dir):
    """Audits player name resolution."""
    click.secho(
        f"--- Auditing Player Name Resolution for {gameweek_dir.upper()} ---", fg="cyan"
    )
    audit_player_name_resolution_v3(gameweek_dir)
    click.secho("--- Player Audit Complete ---", fg="cyan")


if __name__ == "__main__":
    bamf()
