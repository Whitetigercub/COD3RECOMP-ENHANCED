#pragma once
#include <cstdint>
#include <string>

// Make Soldiers More Jolly: custom Santa hats by field-swapping generated
// guest buffers onto stock helmet meshes (see jolly_soldiers.cpp).
// MP registration comes from mp_fixes.cpp's model-parts hook; SP
// registration polls campaign actors (coop.cpp calls JollyFrame).
void JollyRegisterMesh(const std::string& name, uint32_t at);
void JollyFrame(uint8_t* base);
