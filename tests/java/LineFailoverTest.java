package org.zhixiaoce.aperture;

import java.util.Arrays;
import java.util.List;
import java.util.Map;

public final class LineFailoverTest {
    private static int checks;

    private static void check(boolean value, String description) {
        if (!value) throw new AssertionError(description);
        checks++;
    }

    private static List<CinemaCatalog.Channel> channels() {
        return Arrays.asList(
            new CinemaCatalog.Channel("街景", "演示", Arrays.asList("https://demo.invalid/unrelated")),
            new CinemaCatalog.Channel("海岸", "演示", Arrays.asList("https://demo.invalid/one", "https://demo.invalid/two", "https://demo.invalid/three"),
                Map.of(), Arrays.asList(Map.of(), Map.of(), Map.of("User-Agent", "fixture")))
        );
    }

    private static CinemaCatalog.Line vod(String name, String... episodes) {
        CinemaCatalog.Line line = new CinemaCatalog.Line(name);
        for (String episode : episodes) line.episodes.add(new CinemaCatalog.Episode(episode, "https://demo.invalid/episode"));
        return line;
    }

    public static void main(String[] args) throws Exception {
        RecoveryHarness live = new RecoveryHarness();
        live.open(channels(), 1, 1);
        live.fail();
        live.fail();
        check(live.main.posts.size() == 1, "duplicate failures are coalesced");
        live.main.drain();
        check(live.playingIndex == 1 && live.playingLine.equals("线路3"), "failure keeps the same live channel");
        check(live.origin == live.playerBack && "fixture".equals(live.playing.headers.get("User-Agent")), "return route and line headers preserved");
        live.fail();
        live.main.drain();
        check(live.playingLine.equals("线路1"), "remaining lines wrap in order");
        RecoveryHarness.CinemaPlayer failed = live.player;
        live.fail();
        live.main.drain();
        check(live.livePlays == 3 && live.session.state() == PlaybackSession.State.ERROR && failed.released,
            "every line is tried once and terminal failure releases the player");
        live.open(channels(), 0, 0);
        live.fail();
        live.main.drain();
        check(live.livePlays == 4 && live.playingIndex == 0, "single line has no unrelated channel fallback");

        RecoveryHarness vod = new RecoveryHarness();
        vod.vodPlan = new CinemaPlaybackPlan(Arrays.asList(vod("A", "第2集"), vod("B", "第1集"), vod("C", "第1集", "2")), 0, 0, 0);
        vod.fail();
        vod.main.drain();
        check(vod.vodPlays == 1 && vod.vodPlan.line == 2 && vod.vodPlan.episode == 1, "VOD skips lines without the matching episode");
        check(vod.vodPlan.resume == 42000, "VOD retains last playback position");
        vod.hasPlayed = false;
        vod.player.position = 0;
        vod.fail();
        vod.main.drain();
        check(vod.vodPlan.resume == 42000, "preparing failed line cannot erase the resume position");

        RecoveryHarness buffering = new RecoveryHarness();
        buffering.open(channels(), 1, 0);
        buffering.buffering(true);
        buffering.main.advance(10000);
        buffering.buffering(true);
        buffering.main.advance(14999);
        check(buffering.livePlays == 1, "brief buffering does not switch lines");
        buffering.main.advance(1);
        check(buffering.livePlays == 2, "one continuous 25-second buffer triggers recovery even with duplicate events");
        buffering.buffering(true);
        buffering.main.advance(10000);
        buffering.buffering(false);
        buffering.main.advance(25000);
        check(buffering.livePlays == 2, "return to ready cancels the buffer timer");
        buffering.buffering(true);
        buffering.session.pause();
        buffering.main.advance(25000);
        check(buffering.livePlays == 2, "manual pause cancels automatic buffer recovery");

        RecoveryHarness interrupted = new RecoveryHarness();
        interrupted.open(channels(), 1, 0);
        interrupted.fail();
        interrupted.display.focused(false);
        interrupted.display.focused(true);
        interrupted.main.drain();
        check(interrupted.livePlays == 1, "losing focus before queued recovery prevents autoplay");
        RecoveryHarness returned = new RecoveryHarness();
        returned.open(channels(), 1, 0);
        returned.fail();
        returned.generation++;
        returned.main.drain();
        check(returned.livePlays == 1 && returned.session.state() == PlaybackSession.State.PLAYING, "stale callback cannot alter a replacement screen");
        System.out.println(checks + " production line failover assertions passed with playback/scheduler collaborators");
    }
}
