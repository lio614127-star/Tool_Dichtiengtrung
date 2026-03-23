import torch
ckpt = torch.load(r"C:\Users\lio61\AppData\Local\valtec_tts\models\vits-vietnamese\G.pth", map_location='cpu')

if 'model' in ckpt:
    state_dict = ckpt['model']
    for k, v in state_dict.items():
        if "tone_emb" in k or "emb" in k:
            print(f"{k}: {v.shape}")
