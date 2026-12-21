#pragma once

// Solo campaign means observed by the native damage path. Bullet causes use
// the registered weapon definition to distinguish the shotgun from rifles.
constexpr bool Phase4CExplosion(unsigned means)
{
    return means == 4 || means == 6 || means == 10;
}

constexpr bool Phase4CBullet(unsigned means)
{
    return means == 1 || means == 2 || means == 8;
}
