"""Synthetic four-level emitters, two-port photon counting, one-click Bell herald."""
from pathlib import Path
import csv
import numpy as np
from scipy.sparse import csr_matrix, eye, kron, bmat
from scipy.sparse.linalg import expm_multiply

OUT = Path(__file__).resolve().parents[1]/"results/node_pair"
I = eye(16, format="csr")
B = np.eye(4)


def transition(i, j):
    return csr_matrix(np.outer(B[i], B[j]))


def local(op, site):
    return kron(op, eye(4)) if site == 0 else kron(eye(4), op)


def jump(op):
    return kron(op.conjugate(), op)


def generator(eta, phi, memory, mismatch, dark):
    if not np.isfinite([eta, phi, memory, mismatch, dark]).all() or not (
            0 <= eta <= 1 and min(phi, memory, dark) >= 0):
        raise ValueError("Invalid rates")
    h = csr_matrix((16, 16))
    decay = []
    optical = []
    for site in range(2):
        p = [local(transition(i, i), site) for i in range(4)]
        h = h + site*mismatch*(p[2]+p[3]) + 3*p[3]
        # Two parallel optical dipoles, plus distinguishable leakage channels.
        optical.append(np.sqrt(.98)*local(transition(1, 2)+transition(0, 3), site))
        decay.extend([np.sqrt(.02)*local(transition(0, 2), site),
                      np.sqrt(.02)*local(transition(1, 3), site),
                      np.sqrt(2*phi)*p[2], np.sqrt(2*phi)*p[3],
                      np.sqrt(memory/2)*(p[0]-p[1])])
    ports = [(optical[0]+sign*optical[1])/np.sqrt(2) for sign in (1, -1)]
    full = -1j*(kron(I,h)-kron(h.T,I))
    for op in decay+ports:
        loss = op.getH()@op
        full += jump(op)-.5*(kron(I,loss)+kron(loss.T,I))
    plus, minus = [eta*jump(op)+dark*eye(256) for op in ports]
    zero = full-plus-minus
    return bmat([[zero,None,None],[plus,zero,None],[minus,None,zero]], format="csr"), full


def sweep(eta=.75, phi=.001, memory=.0001, mismatch=.05, dark=1e-5, stray=.01, diagnostics=False):
    if not 0 <= stray <= 1:
        raise ValueError("Invalid excitation admixture")
    gen, full = generator(eta, phi, memory, mismatch, dark)
    trace = np.eye(16).flatten()
    if np.max(abs(trace@full)) > 1e-10:
        raise ValueError("Trace drift")
    powers = (.005,.01,.02,.05,.1,.2,.4)
    initial = np.zeros((768,len(powers)), complex)
    for k, power in enumerate(powers):
        v = np.sqrt(1-power)*B[0]+np.sqrt(power)*(np.sqrt(1-stray)*B[2]+np.sqrt(stray)*B[3])
        pair = np.kron(v,v)
        initial[:256,k] = np.outer(pair,pair).flatten()
    state = expm_multiply(12*gen, initial)
    rows = []
    for k, power in enumerate(powers):
        blocks = state[:,k].reshape(3,16,16).transpose(0,2,1)
        if not np.allclose(blocks,blocks.conj().transpose(0,2,1),atol=1e-10,rtol=0) or np.linalg.eigvalsh(blocks).min() < -1e-10:
            raise ValueError("Unphysical count state")
        probs = np.trace(blocks,axis1=1,axis2=2).real
        if sum(probs)>1+1e-10:
            raise ValueError("Count overflow")
        accepted = sum(probs[1:])
        overlap = 0.
        for sign, rho in zip((1,-1), blocks[1:]):
            bell = (np.eye(16)[4]+sign*np.eye(16)[1])/np.sqrt(2)
            overlap += (bell@rho@bell).real
        rows.append(dict(excitation=power, one_click=float(accepted),
                         bell_fidelity=float(overlap/accepted) if accepted>1e-14 else None,
                         multiple_clicks=float(max(0,1-sum(probs)))))
        if diagnostics:
            populations = np.diag(blocks[1]+blocks[2]).real
            logical = float(sum(populations[[0,1,4,5]]))
            odd = float(sum(populations[[1,4]]))
            rows[-1].update(leakage_given_click=float((accepted-logical)/accepted) if accepted>1e-14 else None,
                            odd_success=odd, even_error=logical-odd,
                            ideal_parity_fidelity=float(overlap/odd) if odd>1e-14 else None)
    return rows


def select(rows, target=.99):
    return max((r for r in rows if r["bell_fidelity"] is not None and
                r["bell_fidelity"] >= target), key=lambda r:r["one_click"], default=None)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True,parents=True)
    with (OUT/"synthetic.csv").open("w",newline="") as stream:
        writer = None
        for name, params in [("reference",{}),("dephasing",dict(phi=.03)),
                             ("mismatch",dict(mismatch=.5)),("loss",dict(eta=.3)),
                             ("low_noise",dict(phi=.0001,mismatch=.01,stray=.001,dark=1e-6))]:
            rows = sweep(**params)
            best = select(rows)
            print(name,best,max(r["bell_fidelity"] for r in rows))
            for r in rows:
                row = dict(scenario=name,selected=r is best,**r)
                if writer is None:
                    writer = csv.DictWriter(stream,fieldnames=row,lineterminator="\n")
                    writer.writeheader()
                writer.writerow(row)
