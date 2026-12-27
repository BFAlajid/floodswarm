"""The water spotter: a MobileNetV3 that ImageNet has taught to see, and a small decoder that paints every pixel: no water, water. Light enough for a computer on a drone."""

import torch, torch.nn as nn, torch.nn.functional as F, timm


class Block(nn.Module):
    def __init__(s, a, skip, b):
        super().__init__()
        s.f = nn.Sequential(
            nn.Conv2d(a + skip, a + skip, 3, padding=1, groups=a + skip, bias=False),
            nn.BatchNorm2d(a + skip),
            nn.Conv2d(a + skip, b, 1, bias=False),
            nn.BatchNorm2d(b),
            nn.Hardswish(inplace=True),
        )

    def forward(s, x, y):
        x = F.interpolate(x, size=y.shape[2:], mode="nearest")
        return s.f(torch.cat([x, y], 1))


class Spotter(nn.Module):
    def __init__(s, classes=3, weights=None):
        super().__init__()
        s.enc = timm.create_model("mobilenetv3_large_100", features_only=True, pretrained=False)
        if weights:
            w = torch.load(weights, map_location="cpu", weights_only=True)
            miss = s.enc.load_state_dict(w, strict=False)
            assert not miss.missing_keys, miss.missing_keys[:3]
        c = s.enc.feature_info.channels()  # 16 24 40 112 960
        s.pool = nn.Sequential(nn.AdaptiveAvgPool2d(1), nn.Conv2d(c[4], 128, 1), nn.Hardswish())
        s.low = nn.Sequential(nn.Conv2d(c[4], 128, 1, bias=False), nn.BatchNorm2d(128), nn.Hardswish(inplace=True))
        s.b3, s.b2, s.b1 = Block(128, c[3], 96), Block(96, c[2], 64), Block(64, c[1], 48)
        s.out = nn.Conv2d(48, classes, 1)

    def forward(s, x):
        f = s.enc(x)
        y = s.low(f[4]) + s.pool(f[4])
        y = s.b1(s.b2(s.b3(y, f[3]), f[2]), f[1])
        return s.out(y)  # a quarter of the size of the picture


MEAN, STD = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1), torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)
