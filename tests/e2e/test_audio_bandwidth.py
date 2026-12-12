"""E2E: the voice stays inside its bandwidth budget (ADR 0015).

A listener pays for exactly one stream, the speaker's. It is measured as RTP payload bytes
received (headers are on top). Chrome's fake microphone plays a beep, so this checks the codec
settings, not speech; a real voice with pauses costs less (DTX).
"""

import pytest

from tests.e2e.audio_helpers import connected, hear
from tests.e2e.helpers import Client

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("needs_livekit")]
CAP_KBPS = 16  # PTT_AUDIO_BITRATE default
BUDGET_KBPS = (
    CAP_KBPS  # the average stays under the cap (~12 measured); 24 kbps would trip it
)


def received_kbps(listener: Client, seconds: float = 4.0) -> float:
    before = hear(listener)[0]["bytes"]
    listener.page.wait_for_timeout(int(seconds * 1000))
    return float((hear(listener)[0]["bytes"] - before) * 8 / seconds / 1000)


def test_the_speaker_costs_the_listener_no_more_than_the_voice_budget(
    duo: tuple[Client, Client],
) -> None:
    ana, bob = duo
    connected(ana, bob)
    ana.press()
    bob.until(lambda v: "Hearing ana" in v["audio"], timeout=15)
    bob.page.wait_for_timeout(1500)  # let the encoder settle
    rate = received_kbps(bob)
    assert 0 < rate <= BUDGET_KBPS, (
        f"{rate:.1f} kbps received, budget {BUDGET_KBPS:.1f}"
    )


def test_nothing_is_received_when_nobody_speaks(duo: tuple[Client, Client]) -> None:
    ana, bob = duo
    connected(ana, bob)
    bob.page.wait_for_timeout(2000)
    assert hear(bob) == [] and hear(ana) == []  # no stream at all, not even silence
