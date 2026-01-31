from .base_page_zarplata import BasePageZarplata


class ZarplataSearchPage(BasePageZarplata):
    def setup_filters(self, role_name):
        self.page.goto("https://zarplata.ru")
        self.human_scroll()
        self.page.locator('[data-qa="advanced-search"]').click()
        search = self.page.locator('[data-qa="vacancysearch__keywords-input"]')
        search.click()
        search.fill(role_name)
        name = self.page.locator('[data-qa="cell-text"]')
        if name.count() > 0:
            name.first.click()
        # Регион и удаленка для zarplata
        region = self.page.locator('[data-qa="chip-delete-action-svg"]').first
        if region.is_visible(timeout=1000):
            region.click()
            self.wait_random(500, 800)
        else:
            pass
        self.page.locator('[data-qa="advanced-search__work_format-item_REMOTE"]').click()
        self.page.click('[data-qa="advanced-search-submit-button"]')
        self.page.wait_for_url("**/vacancy**", timeout=15000)
        return self.page.url