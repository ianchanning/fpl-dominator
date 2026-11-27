"""Page Object Model (POM) & Contract Pre-Flight Verifier.

Encapsulates FPL and Fantasy Football Scout portal DOM structures,
locators, and pre-flight health probes to prevent silent selector drift.
"""

import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import click
from playwright.sync_api import BrowserContext, Page, sync_playwright

FPL_TRANSFERS_URL = "https://fantasy.premierleague.com/en/transfers"
FFS_HOME_URL = "https://members.fantasyfootballscout.co.uk/"
FFS_TICKER_URL = "https://members.fantasyfootballscout.co.uk/season-ticker/"

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)


@dataclass
class POMCheckResult:
    """Represents the verification outcome of a single DOM locator."""

    portal: str
    target_name: str
    selector: str
    found: bool
    count: int
    critical: bool
    message: str = ""


@dataclass
class POMReport:
    """Aggregates locator verification results across all Page Objects."""

    results: List[POMCheckResult] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        """Returns True if no critical locators failed."""
        return not any(r.critical and not r.found for r in self.results)

    @property
    def critical_failures(self) -> List[POMCheckResult]:
        """Filters to only failed critical locators."""
        return [r for r in self.results if r.critical and not r.found]

    @property
    def warnings(self) -> List[POMCheckResult]:
        """Filters to non-critical locators that failed."""
        return [r for r in self.results if not r.critical and not r.found]

    def render_cli(self) -> None:
        """Renders an ANSI formatted diagnostic report table to stdout."""
        click.echo("\n" + "=" * 76)
        click.secho(
            "  PAGE OBJECT MODEL (POM) PRE-CHECK DIAGNOSTIC REPORT",
            fg="cyan",
            bold=True,
        )
        click.echo("=" * 76)

        for res in self.results:
            if res.found:
                status_tag = click.style("[PASS]", fg="green", bold=True)
            elif res.critical:
                status_tag = click.style("[FAIL]", fg="red", bold=True)
            else:
                status_tag = click.style("[WARN]", fg="yellow")

            plural = "es" if res.count != 1 else ""
            count_info = f"({res.count} match{plural})" if res.found else "(0 matches)"
            click.echo(
                f" {status_tag} {res.portal:<16} :: {res.target_name:<22} {count_info}"
            )
            if not res.found and res.message:
                click.secho(f"        -> Selector: {res.selector}", fg="bright_black")
                alert_color = "red" if res.critical else "yellow"
                click.secho(f"        -> Alert: {res.message}", fg=alert_color)

        click.echo("-" * 76)
        if self.is_valid:
            if self.warnings:
                click.secho(
                    f"[+] POM Health Verified with {len(self.warnings)} warning(s). "
                    "Ingestion safe to proceed.",
                    fg="green",
                    bold=True,
                )
            else:
                click.secho(
                    "[+] 100% POM Health Verified. All DOM locators intact.",
                    fg="green",
                    bold=True,
                )
        else:
            click.secho(
                "[!] CRITICAL DOM CONTRACT DRIFT: "
                f"{len(self.critical_failures)} essential locator(s) missing!",
                fg="red",
                bold=True,
            )
        click.echo("=" * 76 + "\n")


class BasePage:
    """Base Page Object providing overlay purging and locator probing primitives."""

    def __init__(self, page: Page, portal_name: str):
        self.page = page
        self.portal_name = portal_name

    def purge_onetrust(self) -> None:
        """Removes OneTrust banner overlays and backdrop blockers."""
        try:
            self.page.evaluate(
                """() => {
                const sdk = document.getElementById('onetrust-consent-sdk');
                if (sdk) sdk.remove();
                const filters = document.querySelectorAll(
                    '.onetrust-pc-dark-filter, #onetrust-banner-sdk'
                );
                filters.forEach(f => f.remove());
            }"""
            )
        except Exception:
            pass

    def probe_locator(
        self,
        name: str,
        selector: str,
        critical: bool = True,
        min_count: int = 1,
        timeout_ms: int = 3000,
    ) -> POMCheckResult:
        """Probes the live DOM for an expected locator and returns a diagnostic."""
        try:
            locator = self.page.locator(selector)
            locator.first.wait_for(state="attached", timeout=timeout_ms)
            count = locator.count()
            found = count >= min_count
            msg = (
                f"Found {count} matching elements (expected >= {min_count})."
                if found
                else f"Expected >= {min_count} element(s), but matched only {count}."
            )
            return POMCheckResult(
                portal=self.portal_name,
                target_name=name,
                selector=selector,
                found=found,
                count=count,
                critical=critical,
                message=msg,
            )
        except Exception as exc:
            return POMCheckResult(
                portal=self.portal_name,
                target_name=name,
                selector=selector,
                found=False,
                count=0,
                critical=critical,
                message=f"Timeout or error resolving selector: {exc}",
            )


class FPLSSOPage(BasePage):
    """Page Object for the Premier League Ping SSO login form."""

    USERNAME_SELECTOR = "input#username, input[name='username']"
    PASSWORD_SELECTOR = "input#password, input[name='password']"
    SIGN_IN_BUTTON_SELECTOR = (
        "button#btnSignIn, button[data-skbuttonvalue='SIGNON'], "
        "form#usernamePasswordForm button[type='submit']"
    )

    def __init__(self, page: Page):
        super().__init__(page, "FPL SSO Portal")

    def precheck(self) -> List[POMCheckResult]:
        """Probes login form input elements."""
        results: List[POMCheckResult] = []
        results.append(
            self.probe_locator("Username Input", self.USERNAME_SELECTOR, critical=True)
        )
        results.append(
            self.probe_locator("Password Input", self.PASSWORD_SELECTOR, critical=True)
        )
        results.append(
            self.probe_locator(
                "Sign-In Button", self.SIGN_IN_BUTTON_SELECTOR, critical=True
            )
        )
        return results


class FPLTransfersPage(BasePage):
    """Page Object for the FPL Transfers interface."""

    LOGIN_BUTTON_SELECTOR = (
        "button._loginButton_1mxyv_1, button:has-text('Log in'), a:has-text('Log in')"
    )
    LOGOUT_INDICATOR_SELECTOR = "button:has-text('Log out'), a:has-text('Sign out')"

    TRANSFERS_CANVAS_SELECTOR = (
        "div[role='radiogroup'], table[aria-label='Transfers List']"
    )
    LIST_VIEW_TOGGLE_SELECTOR = (
        "div[role='radiogroup'] >> text='List', button:has-text('List'), "
        "[role='radio']:has-text('List')"
    )
    SQUAD_TABLE_SELECTOR = "table[aria-label='Transfers List'], table._4xqwov8"

    MARKET_FILTER_BUTTON_SELECTOR = (
        "div:has(> button:has-text('Reset')) button._1gkly0o2, "
        "button:has-text('All players'), "
        "button:has-text('Goalkeepers')"
    )
    MARKET_TABLE_SELECTOR = (
        "table[aria-label='All players'], "
        "table[aria-label='Goalkeepers'], "
        "table._1nvnlp41"
    )
    MARKET_NEXT_PAGE_BUTTON_SELECTOR = (
        "div.vzix9s0 button[aria-label='Next'], button[aria-label='Next']"
    )

    def __init__(self, page: Page):
        super().__init__(page, "FPL Transfers")

    def is_authenticated(self) -> bool:
        """Determines if the session is currently authenticated."""
        try:
            return self.page.locator(self.LOGOUT_INDICATOR_SELECTOR).count() > 0
        except Exception:
            return False

    def precheck(self) -> List[POMCheckResult]:
        """Probes Transfers view controls, squad tables, and market components."""
        self.purge_onetrust()
        results: List[POMCheckResult] = []

        # 1. Canvas mounting
        results.append(
            self.probe_locator(
                "Transfers Canvas",
                self.TRANSFERS_CANVAS_SELECTOR,
                critical=True,
                timeout_ms=10000,
            )
        )

        # 2. List view toggle
        results.append(
            self.probe_locator(
                "List View Toggle",
                self.LIST_VIEW_TOGGLE_SELECTOR,
                critical=False,
                timeout_ms=4000,
            )
        )

        # Ensure List view is active before checking squad table
        self.ensure_list_view()

        # 3. Squad table
        results.append(
            self.probe_locator(
                "Squad Table",
                self.SQUAD_TABLE_SELECTOR,
                critical=True,
                timeout_ms=5000,
            )
        )

        # 4. Market filter & table
        results.append(
            self.probe_locator(
                "Market Position Filter",
                self.MARKET_FILTER_BUTTON_SELECTOR,
                critical=True,
                timeout_ms=5000,
            )
        )
        results.append(
            self.probe_locator(
                "Market Player Table",
                self.MARKET_TABLE_SELECTOR,
                critical=True,
                timeout_ms=5000,
            )
        )

        # 5. Pagination button
        results.append(
            self.probe_locator(
                "Market Next Page Button",
                self.MARKET_NEXT_PAGE_BUTTON_SELECTOR,
                critical=False,
                timeout_ms=3000,
            )
        )

        return results

    def ensure_list_view(self) -> None:
        """Switches squad presentation from Pitch view to List view."""
        try:
            toggle = self.page.locator(self.LIST_VIEW_TOGGLE_SELECTOR)
            if toggle.count() > 0 and toggle.first.is_visible():
                toggle.first.click()
                self.page.wait_for_timeout(600)
        except Exception:
            pass


class FFSSeasonTickerPage(BasePage):
    """Page Object for Fantasy Football Scout Season Ticker."""

    GW_SELECT_SELECTOR = (
        "select.gw-select[title*='gameweeks shown'], "
        "div.gw-display-controls select.gw-select"
    )
    VIEW_SELECT_SELECTOR = "div.ticker-controls select.control-select"
    TICKER_CONTAINER_SELECTOR = "div.advanced-ticker"
    TEAM_ROWS_SELECTOR = "div.advanced-ticker .team-row, table.ticker-table tr"

    def __init__(self, page: Page):
        super().__init__(page, "FFS Season Ticker")

    def precheck(self) -> List[POMCheckResult]:
        """Probes FDR Season Ticker controls and data matrix."""
        results: List[POMCheckResult] = []

        results.append(
            self.probe_locator(
                "Gameweek Horizon Select",
                self.GW_SELECT_SELECTOR,
                critical=False,
                timeout_ms=4000,
            )
        )
        results.append(
            self.probe_locator(
                "Ticker View Select",
                self.VIEW_SELECT_SELECTOR,
                critical=True,
                timeout_ms=5000,
            )
        )
        results.append(
            self.probe_locator(
                "Ticker Grid Container",
                self.TICKER_CONTAINER_SELECTOR,
                critical=True,
                timeout_ms=8000,
            )
        )
        results.append(
            self.probe_locator(
                "Ticker Team Rows",
                self.TEAM_ROWS_SELECTOR,
                critical=True,
                min_count=20,
                timeout_ms=5000,
            )
        )

        return results


def run_pom_precheck(
    headless: bool = True,
    check_fpl: bool = True,
    check_ffs: bool = True,
    login_credentials: Optional[Dict[str, str]] = None,
) -> POMReport:
    """Executes a browser pre-check against FPL and FFS portals using POM."""
    report = POMReport()
    creds = login_credentials or {}

    fpl_user = creds.get("FPL_LOGIN") or os.environ.get("FPL_LOGIN", "")
    fpl_pass = creds.get("FPL_PASS") or os.environ.get("FPL_PASS", "")
    ffs_user = creds.get("FFS_LOGIN") or os.environ.get("FFS_LOGIN", "")
    ffs_pass = creds.get("FFS_PASS") or os.environ.get("FFS_PASS", "")

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=headless,
            args=["--no-sandbox", "--disable-setuid-sandbox"],
        )
        context: BrowserContext = browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent=USER_AGENT,
        )
        page: Page = context.new_page()

        try:
            # 1. FPL Probing
            if check_fpl:
                click.echo("[*] Probing Premier League portal DOM contracts...")
                page.goto(FPL_TRANSFERS_URL, wait_until="domcontentloaded")
                transfers_pom = FPLTransfersPage(page)
                transfers_pom.purge_onetrust()

                if not transfers_pom.is_authenticated() and fpl_user and fpl_pass:
                    # Probe login entry
                    login_btn = page.locator(transfers_pom.LOGIN_BUTTON_SELECTOR).first
                    if login_btn.count() > 0:
                        login_btn.click(force=True)
                        sso_pom = FPLSSOPage(page)
                        report.results.extend(sso_pom.precheck())

                        # Fill and submit to reach transfers
                        page.locator(sso_pom.USERNAME_SELECTOR).first.fill(fpl_user)
                        page.locator(sso_pom.PASSWORD_SELECTOR).first.fill(fpl_pass)
                        page.locator(sso_pom.SIGN_IN_BUTTON_SELECTOR).first.click()
                        try:
                            page.wait_for_url(
                                lambda u: (
                                    "account.premierleague.com" not in u
                                    and "fantasy.premierleague.com" in u
                                ),
                                timeout=20000,
                            )
                            page.goto(FPL_TRANSFERS_URL, wait_until="domcontentloaded")
                        except Exception:
                            pass

                # Probe Transfers Interface
                report.results.extend(transfers_pom.precheck())

            # 2. FFS Probing
            if check_ffs:
                click.echo("[*] Probing Fantasy Football Scout portal DOM contracts...")
                page.goto(FFS_TICKER_URL, wait_until="domcontentloaded")

                # If login required
                login_user_loc = page.locator(
                    "input[name='username'], input#user_login"
                )
                if login_user_loc.count() > 0 and ffs_user and ffs_pass:
                    login_user_loc.first.fill(ffs_user)
                    page.locator(
                        "input[name='password'], input#user_password"
                    ).first.fill(ffs_pass)
                    submit = page.locator(
                        "button#loginButton, button[name='login'], "
                        "input[type='submit'][name='commit']"
                    ).first
                    if submit.count() > 0:
                        submit.click()
                        page.wait_for_timeout(2000)
                        page.goto(FFS_TICKER_URL, wait_until="domcontentloaded")

                ticker_pom = FFSSeasonTickerPage(page)
                report.results.extend(ticker_pom.precheck())

        finally:
            context.close()
            browser.close()

    return report
