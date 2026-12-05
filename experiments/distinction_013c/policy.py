"""Pure pre-outcome decision, priced on its authorized information only."""
from .market import setup_quote
from .wire import LENGTH

SAMPLE=16


def decide(arm,horizon,nib,last,history):
    if arm=="volume":
        samples,den,bad,work=0,1,1,1
    else:
        sample=list(range(16)) if arm=="uniform" else history
        samples=0 if arm=="uniform" else SAMPLE
        den=len(sample)
        bad=sum(last[x]==255 for x in sample)
        work=2*den
    mode="direct" if arm=="source_free" else "learned"
    # Use uniform possible high nibbles conditional on each witnessed low nibble.
    if mode=="direct":
        bad8=0
        for x in sample:
            for hi in range(16):
                endpoints={nib[(nib[(s<<4)|hi]<<4)|x] for s in range(4)}
                bad8+=len(endpoints)>1
        den*=16
        bad*=16
        work+=16*16*9
    else:
        bad8=bad
    gross=horizon*LENGTH*(6*bad-2*bad8)
    fee=setup_quote(mode)*den
    return dict(mode=mode if gross>fee else "base", samples=samples,work=work+8,
                denominator=den,forecast_gross_numerator=gross,setup_numerator=fee)
