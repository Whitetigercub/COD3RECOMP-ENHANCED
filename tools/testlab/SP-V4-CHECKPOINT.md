# SP V4 playable checkpoint

Implementation 67aca45fb4a3d0dd9c3211a6b2ac1d423dbc178a on feat/enhanced-test-lab
follows V1 faeb070, V2 78d4b41, V3 6abb8be and V3.1 f060e93.

Replacing the BSP leaf assignments with a single cell blocked campaign
initialization. The actor inventory fell from 15 to zero and the title
stayed up. The specific script wait remains unknown. Preserving the BSP,
putting the room in cell 9 and moving both the spawn and script origin
to (-440,-4190,484) resolved startup and the initial scripted relocation.
Two fresh loads worked. Feet stayed at z=480 during movement and the
player remained inside through the 130-second test. Campaign smoke can
remain visible. Distinct cast shadows remain unverified. All 22 checks
passed again with 18 existing native test executables and four Python tests.

## Reproduction

Use Windows and Python 3.11 from the repository root. Supply the original
game and SP runtime paths, including adjacent DLLs and CoD3Recomp.ini.
Keep output on the game volume. Use new directories for every build and
session. Quit interactive play before verification. Reset with a new session.
Keep generated files private. Never edit hardlinked game files in place.

```bat
python -B tools/testlab/build_lab_sp.py --tools tools --game "D:\StockGame" --output "D:\V4-copy" --v4
python -B tools/testlab/launch_lab_sp.py --exe "D:\Runtime\CoD3.exe" --game "D:\V4-copy" --session "D:\V4-play-01"
python -B tools/testlab/launch_lab_sp.py --exe "D:\Runtime\CoD3.exe" --game "D:\V4-copy" --session "D:\V4-check-01" --verify --seconds 130
```

## SHA-256

CoD3.exe `accc0b8b970ed783df9593e377f63e319d0f6060b19f1a3ae7dc4d76b241e0a1`

Stock and V4 chambois.btrb `959ebb48c3fdab23f03fa9bc0c908de3ca1f2dad948cb991b6e327ec78c0fb96`

| Archive in sp/chambois | Stock | V4 |
|---|---|---|
| chambois.cod | e7ba573cee97efb673e42520076c88bec8fbcd35fc86fb5b323d0f210470dbac | cdeaeae1874fc344b3e44b0fe4ee2633addacde74ed032798dd72287cf0cffbe |
| zn01.cod | f66e6567767a48e297911e272b6354fd2d24732453695aa97b0cc591d52ffdf1 | 5679f296f892d52edcf7755ac308f463bd95f2e674db9000421cf052aab6f763 |
| zn02.cod | b3f87295fa197a8fea3259ef129d88a781fa51fbbce24a9f1f218e38794f4b3e | 1e69303d4e2447098c0de5960f55208457da5a9945daa5893bc4e26b1778c52a |
| zn03.cod | 1a6fb13f3f8e8bd5d9cd3938ce8fb1d67ccd8c707dadf7e4367e83cfbd772cfb | cadbe8143d781b4e79e161c1079194873d0dd1eda53c4b9d773e1c238372126d |
| zn05.cod | cdf4b7120b17b53aa4623d1e2af839964bf2b953c3829d8612f6bc9f92b0943c | 595acd2c9af9bd038e52c77513e55deb1a14e1f9518cac855e5049b9b3015600 |
| zn06.cod | 27409625a787eea9ab0833c66b0e3a232c845f1917dbd65fcfcd2488c805be8f | f6c26bde8a0837794db49cd1072266406209728f41d198cab9da9ebcc4190315 |
| zn07.cod | 19414c43e36a0972c7d229a580d0529a5dfc2ebe9b6cd2f1345cb5a410de72ea | 2c2d802ee0f25114c82be1b719ec32281dd6eb5c1bbd3cd8a16cf8f0d55baa83 |
