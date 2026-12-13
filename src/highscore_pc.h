// High Score Mode 2.0: Retro Computer Desk where you pick the number of games (N)
// and an optional seed, play a variable-length seeded gauntlet, and save/replay seeds.
#pragma once
#include "disc_meta.h"
#include "raylib.h"
#include <cstdint>
#include <string>
#include <vector>

class Renderer;

struct PcSlot {
    std::string folder;
    std::string title;
    uint32_t discSeed = 0;
    bool played = false;
    int score = 0;
    std::string detail;
};

struct PcScoreEntry {
    std::string seed;
    int count = 0;
    std::string name;
    int totalScore = 0;
    std::string date;
    std::vector<PcSlot> slots;
};

class HighScorePC {
public:
    enum Result {
        NONE,
        EXIT_PC,      // stand up back to Hub 2.0 / Editor
        LAUNCH_DISC,  // launch currentSlot() in challenge_mode()
    };

    void open(Renderer* r, const std::vector<std::string>& discFolders);
    void recordDiscScore(int score, const std::string& detail);
    void abortRun();
    Result frame();
    void unload();

    bool runActive() const { return active; }
    int currentIndex() const { return runIdx; }
    int totalCount() const { return (int)lineup.size(); }
    const PcSlot& currentSlot() const { return lineup[runIdx]; }
    int combinedScore() const;
    const std::string& activeSeed() const { return runSeed; }

    void debugState(const std::string& s);

private:
    enum State { SIT_IN, SETUP, BOARD, INTERMISSION, RESULTS };

    Renderer* R = nullptr;
    std::vector<DiscMeta> allDiscs;
    std::vector<int> quickIndices;

    Mesh boxMesh{};
    Texture2D deskTex{}, wallTex{}, kbdTex{};
    bool made = false;

    State state = SIT_IN;
    float time = 0.0f;

    // Setup state
    int gameCount = 3;            // 1..10
    std::string seedInput;        // user-typed seed (empty = roll fresh on start)
    bool seedFocused = false;
    std::string runSeed;          // resolved "<N>-<CODE>" for current/last run

    // Active run state
    std::vector<PcSlot> lineup;
    bool active = false;
    int runIdx = 0;

    // Results & leaderboard state
    std::vector<PcScoreEntry> entries;
    int boardFilter = 0;          // 0 = same count (N), 1 = exact seed, 2 = all
    int boardScroll = 0;
    std::string playerName;
    bool resultSaved = false;
    int savedRank = -1;

    void makeAssets();
    void buildLineup(const std::string& seedStr);
    std::string rollFreshSeed(int n) const;
    void loadScores();
    void saveScore(const PcScoreEntry& e);
    std::vector<int> filteredEntries() const;
    void playClick(bool good = true);

    void drawDesk3D();
    void drawSetupUI(Vector2 m);
    void drawBoardUI(Vector2 m);
    void drawIntermissionUI(Vector2 m);
    void drawResultsUI(Vector2 m);
    Result handleSetupInput(Vector2 m);
    Result handleBoardInput(Vector2 m);
    Result handleIntermissionInput(Vector2 m);
    Result handleResultsInput(Vector2 m);
};
