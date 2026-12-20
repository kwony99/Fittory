"""ST-GCN++ COCO/joint port of OpenMMLab MMAction2 (Apache-2.0).

Copyright (c) OpenMMLab. All rights reserved.
Modified for Fittory: fixed released configuration, plain PyTorch modules,
split backbone for cached fine-tuning, exercise heads and common-8 adapter.
See models/external/stgcnpp_ntu60_2d/source.json and upstream/LICENSE.
Only the selected 2D, adaptive-init, residual-GCN, multi-scale-TCN model is supported.
"""
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

FORMAT = "fittory-stgcnpp-v1"
CHECKPOINT = "runs/exercise_stgcnpp_v1/model.pt"
COCO_JOINTS = (5, 6, 11, 12, 13, 14, 15, 16)
ADAPTER = "common8-torso-centered-scale0.35-linear100-coco17-mask-v1"


def adapt_common8(x):
    """B,48,16 -> B,1,100,17,3, identically during training and serving.

    Missing face/arms have x=y=score=0; observed joints score=1 (availability,
    not detector confidence). Fixed torso scale retains exercise geometry.
    This is an intentional adaptation, NOT upstream image normalization.
    One person is used, unlike the upstream two-person padded pipeline.
    """
    if x.ndim != 3 or x.shape[1:] != (48, 16) or not torch.isfinite(x).all():
        raise ValueError("Expected finite B x 48 x 16 common skeletons")
    xy = F.interpolate(x.transpose(1, 2), size=100, mode="linear", align_corners=True)
    xy = xy.transpose(1, 2).reshape(-1, 100, 8, 2) * .35
    out = x.new_zeros((len(x), 1, 100, 17, 3))
    out[:, 0, :, COCO_JOINTS, :2] = xy
    out[:, 0, :, COCO_JOINTS, 2] = 1
    return out


def coco_adjacency():
    inward = [(15, 13), (13, 11), (16, 14), (14, 12), (11, 5), (12, 6),
              (9, 7), (7, 5), (10, 8), (8, 6), (5, 0), (6, 0),
              (1, 0), (3, 1), (2, 0), (4, 2)]
    def matrix(edges):
        a = np.zeros((17, 17), dtype=np.float32)
        for i, j in edges:
            a[j, i] = 1
        degree = a.sum(0)
        return a / np.where(degree > 0, degree, 1)[None]
    return torch.from_numpy(np.stack((np.eye(17, dtype=np.float32), matrix(inward),
                                     matrix([(j, i) for i, j in inward]))))


class UnitGCN(nn.Module):
    def __init__(self, cin, cout, a):
        super().__init__()
        self.A = nn.Parameter(a.clone())
        self.bn = nn.BatchNorm2d(cout)
        self.conv = nn.Conv2d(cin, cout * 3, 1)
        self.down = (nn.Sequential(nn.Conv2d(cin, cout, 1), nn.BatchNorm2d(cout))
                     if cin != cout else nn.Identity())

    def forward(self, x):
        n, _, t, v = x.shape
        res = self.down(x)
        x = self.conv(x).view(n, 3, -1, t, v)
        x = torch.einsum("nkctv,kvw->nctw", x, self.A).contiguous()
        return F.relu(self.bn(x) + res)


class UnitTCN(nn.Module):
    def __init__(self, cin, cout, kernel=1, stride=1, dilation=1, norm=True):
        super().__init__()
        self.conv = nn.Conv2d(cin, cout, (kernel, 1), stride=(stride, 1),
                              padding=((kernel - 1)*dilation//2, 0), dilation=(dilation, 1))
        self.bn = nn.BatchNorm2d(cout) if norm else nn.Identity()

    def forward(self, x):
        return self.bn(self.conv(x))


class MultiScaleTCN(nn.Module):
    def __init__(self, channels, stride):
        super().__init__()
        mid = channels // 6
        branches = []
        for i in range(6):
            c = channels - mid*5 if i == 0 else mid
            if i == 5:
                branches.append(nn.Conv2d(channels, c, 1, stride=(stride, 1)))
            else:
                temporal = (nn.MaxPool2d((3, 1), stride=(stride, 1), padding=(1, 0))
                            if i == 4 else UnitTCN(c, c, 3, stride, i+1, norm=False))
                branches.append(nn.Sequential(nn.Conv2d(channels, c, 1), nn.BatchNorm2d(c),
                                              nn.ReLU(), temporal))
        self.branches = nn.ModuleList(branches)
        self.transform = nn.Sequential(nn.BatchNorm2d(channels), nn.ReLU(), nn.Conv2d(channels, channels, 1))
        self.bn = nn.BatchNorm2d(channels)

    def forward(self, x):
        return self.bn(self.transform(torch.cat([branch(x) for branch in self.branches], dim=1)))


class Block(nn.Module):
    def __init__(self, cin, cout, a, stride=1, residual=True):
        super().__init__()
        self.gcn = UnitGCN(cin, cout, a)
        self.tcn = MultiScaleTCN(cout, stride)
        self.residual = (UnitTCN(cin, cout, stride=stride) if cin != cout or stride != 1
                         else nn.Identity()) if residual else None

    def forward(self, x):
        res = self.residual(x) if self.residual is not None else 0
        return F.relu(self.tcn(self.gcn(x)) + res)


class Backbone(nn.Module):
    def __init__(self):
        super().__init__()
        self.data_bn = nn.BatchNorm1d(51)
        a = coco_adjacency()
        channels = [3, 64, 64, 64, 64, 128, 128, 128, 256, 256, 256]
        self.gcn = nn.ModuleList([Block(channels[i], channels[i+1], a,
                                       2 if i in (4, 7) else 1, i != 0) for i in range(10)])

    def prefix(self, x, stop=8):
        n, m, t, v, c = x.shape
        x = x.permute(0, 1, 3, 4, 2).contiguous()
        x = self.data_bn(x.view(n*m, v*c, t))
        x = x.view(n, m, v, c, t).permute(0, 1, 3, 4, 2).contiguous().view(n*m, c, t, v)
        for block in self.gcn[:stop]:
            x = block(x)
        return x

    def suffix(self, x, start=8):
        for block in self.gcn[start:]:
            x = block(x)
        return x

    def forward(self, x):
        n, m = x.shape[:2]
        z = self.suffix(self.prefix(x))
        return z.reshape(n, m, *z.shape[1:])


class ExerciseSTGCN(nn.Module):
    def __init__(self):
        super().__init__()
        self.backbone = Backbone()
        self.action = nn.Linear(256, 3)
        self.quality = nn.Linear(256, 2)
        self.dropout = nn.Dropout(.2)

    def from_prefix(self, x):
        z = self.dropout(self.backbone.suffix(x).mean(dim=(2, 3)))
        return self.action(z), self.quality(z)

    def forward(self, common):
        return self.from_prefix(self.backbone.prefix(adapt_common8(common)))
