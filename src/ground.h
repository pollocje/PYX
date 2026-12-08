// Diggable ground: a heightfield of solid earth with loose dirt on top. Loose dirt slides until no
// slope is steeper than its angle of repose (the sandpile rule), so dumped dirt makes real cones,
// and dirt pushed over the edge of a hole slumps into it. Solid ground stays where it is.
#pragma once
#include "raylib.h"
#include <string>
#include <vector>

class Renderer;

namespace ground {

struct Pile {
    float height = 0, x = 0, z = 0;  // the tallest point above the original surface
    float width = 0;                 // across its footprint (the wider of its x and z spans)
    float volume = 0;                // above the original surface, m^3
};

// Makes a w x d cell ground (cell metres each) with its corner at (x0, z0), flat at height h.
// Nothing is ever dug below `floor`. `angle` is the loose dirt's angle of repose in degrees.
void make(int w, int d, float cell, float x0, float z0, float h, float floor, float angle);
void clear();  // frees it (GPU meshes too)
bool exists();

void setColors(Color top, Color loose);    // untouched surface, loose dirt
void addLayer(float depth, Color c);       // solid earth from `depth` m below the original surface down

float height(float x, float z);  // surface (solid + loose), smoothed between cells
float solid(float x, float z);   // the cell's solid earth
float loose(float x, float z);   // the cell's loose dirt depth

// Scoops out up to `vol` m^3 from a ball of radius r around (x, y, z): loose dirt first, then solid.
// bank = solid earth removed, looseOut = loose dirt removed.
void dig(float x, float y, float z, float r, float vol, float* bank, float* looseOut);
// Drops vol m^3 of loose dirt in a heap of radius r at (x, z). Returns what fit (all of it, unless
// off the edge).
float dump(float x, float z, float r, float vol);
// Lets loose dirt slide; returns how many cells moved in the last step. Runs a few times every frame
// by itself, call it for more.
int settle(int steps);
// Where a ray first meets the ground, or false.
bool ray(Vector3 o, Vector3 dir, float dist, Vector3* hit);
// The biggest mound above the original surface (dirt above `min` m counts as part of it).
Pile pile(float min);
// The deepest point below the original surface, and how much has been dug out below it (m^3).
void hole(float* depth, float* volume);

// Where loose dirt slid since the last call (a sample of the busiest spots, for drawing grains):
// position, the way it went across the ground, and how much (m of height).
struct Slide { float x, y, z, dx, dz, amount; };
std::vector<Slide> slides();

void draw(Renderer& r, int tex);
// Writes / reads the whole ground (for saved games). load fails if the file is a different size.
bool saveTo(const std::string& path);
bool loadFrom(const std::string& path);

}  // namespace ground
