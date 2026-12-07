// Tabletop main hub (CD wallet on left, glowing CRT leaderboard on right) and
// the Tony Hawk-style 3D High Score Challenge showcase, intermission, and leaderboard.
#pragma once
#include "disc_meta.h"
#include "particles.h"
#include "raylib.h"
#include <cstdint>
#include <string>
#include <vector>

class Renderer;

enum class ChallengeType { MIX = 0, DAILY, QUICK, ENDURANCE, SIMPLE, COUNT };

struct ChallengeSlot {
    std::string folder;
    std::string title;
    uint32_t discSeed = 0;
    bool played = false;
    int score = 0;
    std::string detail;
};

struct LeaderboardEntry {
    ChallengeType type = ChallengeType::MIX;
    std::string seed;
    std::string name;  // player initials (1..6 chars)
    std::string date;  // YYYY-MM-DD
    int totalScore = 0;
    std::string discFolder[3];
    std::string discTitle[3];
    int discScore[3] = {0, 0, 0};
    std::string discDetail[3];
};

class HighScoreHub {
public:
    enum Result {
        NONE,
        OPEN_DISCS,   // user picked the CD wallet on the left
        OPEN_EDITOR,  // user pressed Esc from the desk
        LAUNCH_DISC,  // start the next disc in an active 3-disc challenge
    };

    void open(Renderer* r, const std::vector<std::string>& discFolders, bool openCrt = false);
    void recordDiscScore(int score, const std::string& detail);
    void abortChallenge();

    Result frame();
    void unload();

    bool challengeRunning() const { return runActive; }
    int currentDiscIndex() const { return runIndex; }
    const ChallengeSlot& currentSlot() const { return lineup[runIndex]; }
    int combinedScore() const;
    const std::string& activeSeed() const { return seedText; }
    ChallengeType activeType() const { return type; }

    void debugState(const std::string& s);

    // The disc case opened from the desk sits on it: this maps the case's space onto the desk's,
    // and drawDeskForCase() draws the desk around it, in the case's space, with the case's camera.
    static Matrix caseToDesk();
    void drawDeskForCase();

private:
    enum State {
        DESK,
        ZOOM_WALLET,
        ZOOM_CRT,
        UNZOOM_CRT,
        CRT_SETUP,
        CRT_BOARD,
        INTERMISSION,
        SPIN_LAUNCH,
        RESULTS,
    };

    struct DiscItem {
        DiscMeta meta;
        Texture2D tex{};
    };

    Renderer* R = nullptr;
    std::vector<DiscItem> allDiscs;
    std::vector<int> hsIndices;

    Mesh discMesh{}, shellMesh{}, quadMesh{};
    Texture2D coverTex{}, sheenTex{}, dataTex{}, tableTex{}, floorTex{};
    RenderTexture2D crtPreviewRt{};
    bool made = false;

    State state = DESK;
    float time = 0;
    float spin = 0;

    // Smooth desk hover & camera state (no snapping!)
    int deskSel = 0;           // 0 = wallet (left), 1 = CRT (right)
    float deskBlend = 0.0f;    // smoothly damped 0..1 between wallet and CRT
    float walletLift = 0.0f;   // smoothly damped 0..1
    float crtGlow = 0.0f;      // smoothly damped 0..1
    Vector3 zoomFromPos{};
    Vector3 zoomFromTgt{};
    float zoomFromFov = 46.0f;
    Vector2 lastMouse{};
    ParticleSystem sparkle;

    // THPS-style showcase state
    ChallengeType type = ChallengeType::DAILY;
    std::string seedText = "PYX777";
    std::string customSeed = "PYX777";
    bool editingSeed = false;
    float swapAnim = 1.0f;     // 0..1 whip-in animation when flipping modes or rolling seed
    int swapDir = 1;           // -1 or +1
    float discHover[3] = {0, 0, 0};
    float discSpinBoost[3] = {0, 0, 0};
    Color themeCol{255, 200, 56, 255};  // smoothly lerped spotlight theme color

    ChallengeSlot lineup[3];
    int lineupDiscIdx[3] = {-1, -1, -1};
    bool runActive = false;
    int runIndex = 0;

    // Leaderboard persistence & browser state
    std::vector<LeaderboardEntry> entries;
    bool boardSeedOnly = true;
    int boardSel = 0;
    int boardScroll = 0;
    std::string playerName;
    bool resultSaved = false;
    bool isNewRecord = false;
    int savedRank = -1;

    void makeAssets();
    void rebuildLineup(bool animate = true, int dir = 1);
    void rollRunSeeds();
    void loadLeaderboard();
    void saveLeaderboard() const;
    std::vector<int> filteredEntries() const;
    int bestForCurrentSeed(std::string* outName = nullptr, int* outRuns = nullptr) const;
    void refreshCrtPreview();
    void sound(int kind);

    // Camera & 3D drawing
    Camera3D liveDeskCamera() const;
    Camera3D zoomDeskCamera(bool toCrt, float k) const;
    void drawDesk3D(const Camera3D& cam, bool wallet = true);
    void drawDisc3D(int allIdx, Matrix m, float shine);
    void drawStage3D(bool showDiscs, bool intermissionMode);
    void drawShowcaseHud();
    void drawBoardHud();
    void drawIntermissionHud();
    void drawResultsHud();

    // Input handlers
    Result deskInput();
    Result showcaseInput();
    Result boardInput();
    Result intermissionInput();
    Result resultsInput();

    void beginZoom(State target);
    void set(State s) { state = s; time = 0; }
};

const char* challengeTypeName(ChallengeType t);
const char* challengeTypeShort(ChallengeType t);
