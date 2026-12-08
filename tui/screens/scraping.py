import sys
from textual import work
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import Screen
from textual.widgets import Label, ProgressBar

from tui.helpers import rate_source
from tui.i18n import tr
from tui.trackers import TUIProgressDialog

class ScrapingScreen(Screen):
    def __init__(self, item, queue=None):
        super().__init__()
        self.item = item
        self.queue = queue or [item]
        self.dialog = TUIProgressDialog()
        self.timer = None

    def compose(self) -> ComposeResult:
        with Vertical(id="scraping-pane"):
            yield Label(tr("scraping_title", title=self.item.title), id="scrape-title")
            yield ProgressBar(total=100, id="scrape-bar")
            yield Label(tr("scraping_progress_init"), id="scrape-stats")
            yield Label("", id="scrape-providers")

    def on_mount(self) -> None:
        self.timer = self.set_interval(0.1, self.update_ui)
        self.run_scraping()
        if hasattr(self.app, "discord_rpc") and self.app.discord_rpc:
            if self.item.ref.is_episode:
                show_title = self.item.vtag.getTvShowTitle() or self.item.title
                ep_text = tr("rpc_scraping_ep", title=self.item.title, season=self.item.season, episode=self.item.episode)
                state_val = ep_text
                details_val = show_title
            else:
                state_val = tr("rpc_scraping")
                details_val = self.item.title
            poster_url = None
            if hasattr(self.item, 'getArt'):
                poster_url = self.item.getArt("poster") or self.item.getArt("tvshow.poster") or self.item.getArt("thumb") or self.item.getArt("landscape")
            self.app.discord_rpc.set_status(state_val, details_val, is_scraping=True, poster_url=poster_url)

    @work(thread=True)
    def run_scraping(self):
        try:
            from lib.ff.sources import sources
            from tui.helpers import prepare_scraping_query

            ffitem, query = prepare_scraping_query(self.item)

            sf = sources()
            sf.getConstants(ffitem=ffitem)
            found = sf.get_sources(**query, progress_dialog=self.dialog)
            self.app.call_from_thread(self.scraping_finished, sf, found)
        except Exception as e:
            import traceback
            traceback.print_exc(file=sys.stderr)
            self.app.call_from_thread(self.scraping_finished, None, [])

    def update_ui(self):
        bar = self.query_one(ProgressBar)
        bar.progress = self.dialog.percent
        self.query_one("#scrape-stats", Label).update(tr("scraping_done", percent=self.dialog.percent))
        
        provs = self.dialog.providers
        if provs:
            prov_text = f"[bold cyan]{tr('scraping_active_plugins', count=len(provs))}[/bold cyan] " + ", ".join(provs[:12])
            if len(provs) > 12:
                prov_text += "..."
            self.query_one("#scrape-providers", Label).update(prov_text)

    def scraping_finished(self, sf, found):
        if self.timer: self.timer.stop()
        
        from lib.ff.settings import settings
        is_advanced = settings.getString("tui.advanced_mode") == "true"
        
        if is_advanced:
            from tui.screens.scraper_status import ScraperStatusScreen
            self.app.switch_screen(ScraperStatusScreen(self.dialog.scraper_statuses, found, self.queue))
        else:
            self.proceed_after_scraping(found)

    def proceed_after_scraping(self, found):
        cf_failed_providers = []
        for name, status in self.dialog.scraper_statuses.items():
            status_lower = str(status).lower()
            if "403" in status_lower or "503" in status_lower or "forbidden" in status_lower or "cloudflare" in status_lower:
                cf_failed_providers.append(name.upper())

        if not found:
            if cf_failed_providers:
                from tui.screens.alert import AlertScreen
                msg = tr("cf_blocked_alert", providers=", ".join(cf_failed_providers))
                def on_alert_close(_=None):
                    if len(self.queue) > 1:
                        self.queue.pop(0)
                        self.app.switch_screen(ScrapingScreen(self.queue[0], self.queue))
                    else:
                        self.app.pop_screen()
                self.app.push_screen(AlertScreen(msg), on_alert_close)
            else:
                self.notify(tr("no_sources_found"), severity="warning")
                if len(self.queue) > 1:
                    self.queue.pop(0)
                    self.app.switch_screen(ScrapingScreen(self.queue[0], self.queue))
                else:
                    self.app.pop_screen()
            return

        if cf_failed_providers:
            self.notify(
                tr("cf_blocked_toast", providers=", ".join(cf_failed_providers)),
                severity="error",
                timeout=7.0
            )

        found.sort(key=rate_source, reverse=True)
        if len(self.queue) > 1:
            from tui.screens.download import DownloadScreen
            self.app.switch_screen(DownloadScreen(found, self.queue))
        else:
            from tui.screens.source_select import SourceSelectScreen
            self.app.switch_screen(SourceSelectScreen(found, self.queue))
