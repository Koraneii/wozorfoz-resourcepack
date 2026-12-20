import librosa,numpy as np,json
y,sr=librosa.load('boom.mp3',sr=22050,mono=True)
dur=len(y)/sr
tempo,beats=librosa.beat.beat_track(y=y,sr=sr,units='frames')
bt=librosa.frames_to_time(beats,sr=sr)
hop=512
rms=librosa.feature.rms(y=y,hop_length=hop)[0]
S=np.abs(librosa.stft(y,hop_length=hop))
freqs=librosa.fft_frequencies(sr=sr)
low=S[freqs<150].mean(0); high=S[freqs>4000].mean(0)
t=librosa.frames_to_time(np.arange(len(rms)),sr=sr,hop_length=hop)
def moy(a,t0,t1): m=(t>=t0)&(t<t1); return float(a[m].mean()) if m.any() else 0
print('tempo',tempo,'beats',len(bt),'first',bt[:6].round(3),'dur',dur)
ibi=np.diff(bt);print('ibi median',np.median(ibi))
# per bar (4 beats)
bars=bt[::4]
rows=[]
for i in range(len(bars)-1):
    a,b=bars[i],bars[i+1]
    rows.append((round(a,2),moy(rms,a,b),moy(low,a,b),moy(high,a,b)))
R=np.array([r[1:] for r in rows]);R=R/R.max(0)
for r,n in zip(rows,R): print(f"{r[0]:7.2f} rms {n[0]:.2f} low {n[1]:.2f} high {n[2]:.2f} "+'#'*int(n[0]*30))
# segmentation
mf=librosa.feature.mfcc(y=y,sr=sr,hop_length=hop,n_mfcc=13)
ch=librosa.feature.chroma_cqt(y=y,sr=sr,hop_length=hop)
F=np.vstack([librosa.util.normalize(mf,axis=1),ch])
Fs=librosa.util.sync(F,beats)
bd=librosa.segment.agglomerative(Fs,12)
print('segments',[round(float(bt[min(b,len(bt)-1)]),2) for b in bd])
json.dump({'tempo':float(np.atleast_1d(tempo)[0]),'beats':bt.tolist(),'dur':dur},open('beats.json','w'))
