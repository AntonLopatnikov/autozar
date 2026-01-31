from pages.search_page_zarplata import ZarplataSearchPage
from pages.vacancy_page_zarplata import ZarplataVacancyHandler


def test_zarplata_auto_apply_flow(page):
    search = ZarplataSearchPage(page)
    search_url = search.setup_filters('QA engineer')
    handler = ZarplataVacancyHandler(page, search_url)
    handler.run_auto_apply_flow(max_pages=40)