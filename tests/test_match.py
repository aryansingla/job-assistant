from jobhunt.match.score import score_job
from jobhunt.models import Job


def test_india_backend_match():
    job = Job(
        id="t1",
        company="Acme",
        title="Software Engineer",
        url="https://example.com",
        source="greenhouse",
        location="Bengaluru, India",
        description="Build APIs with Python, Redis, AWS SQS and microservices.",
    )
    scored = score_job(job)
    assert scored is not None
    assert scored.track == "india"
    assert scored.score >= 8


def test_us_visa_track():
    job = Job(
        id="t2",
        company="USCo",
        title="Software Engineer",
        url="https://example.com",
        source="ashby",
        location="San Francisco, CA (Remote)",
        description="Python TypeScript AWS. We offer H-1B visa sponsorship for this role.",
    )
    scored = score_job(job)
    assert scored is not None
    assert scored.track == "us_visa"


def test_drops_senior():
    job = Job(
        id="t3",
        company="X",
        title="Senior Software Engineer",
        url="https://example.com",
        source="lever",
        location="India",
        description="Python AWS Redis microservices TypeScript",
    )
    assert score_job(job) is None


def test_global_remote():
    job = Job(
        id="t4",
        company="RemoteCo",
        title="Backend Engineer",
        url="https://example.com",
        source="greenhouse",
        location="Remote · Worldwide",
        description="Node.js TypeScript Redis AWS microservices distributed systems",
    )
    scored = score_job(job)
    assert scored is not None
    assert scored.track == "global_remote"
