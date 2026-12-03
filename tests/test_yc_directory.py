from jobhunt.sources import yc


def test_list_hiring_slugs_smoke():
    from jobhunt.http import Http

    http = Http(delay=0.05)
    slugs = yc.list_hiring_slugs(http, max_companies=5)
    assert len(slugs) >= 1
    assert slugs[0][0]  # slug
    # fetch jobs for first company
    jobs = yc.fetch(http, slugs[0][1], slugs[0][0])
    assert isinstance(jobs, list)
