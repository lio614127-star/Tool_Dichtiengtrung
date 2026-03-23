import torch
ckpt = torch.load(r"C:\Users\lio61\AppData\Local\valtec_tts\models\vits-vietnamese\G.pth", map_location='cpu')

if 'model' in ckpt:
    state_dict = ckpt['model']
    keys_of_interest = ['enc_p.emb.weight', 'enc_p.tone_emb.weight', 'enc_p.language_emb.weight']
    for k in keys_of_interest:
        if k in state_dict:
            print(f"{k}: {state_dict[k].shape}")
        else:
            print(f"{k} NOT FOUND")
