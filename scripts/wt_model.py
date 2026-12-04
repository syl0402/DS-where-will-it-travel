"""Models and the main metric (plan 6, 7)."""
import warnings

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from sklearn.neural_network import MLPClassifier

import wt_feat as f

EPOCHS, SEEDS = 30, 5


def mat(F, cols, mask=None):
    A = np.stack([F[c] for c in cols], -1)
    return A[mask] if mask is not None else A.reshape(-1, len(cols))


class Scaler:
    def __init__(self, A, cols):
        cont = np.array([c not in f.BINARY for c in cols])
        self.mu = np.where(cont, A.mean(0), 0.0)
        self.sd = np.where(cont, np.where(A.std(0) > 0, A.std(0), 1), 1.0)

    def __call__(self, A):
        return (A - self.mu) / self.sd


class Logit:
    def __init__(self, cols):
        self.cols = cols

    def fit(self, F, X, O):
        A = mat(F, self.cols, O)
        self.sc = Scaler(A, self.cols)
        self.m = LogisticRegression(C=0.1, max_iter=2000, tol=1e-8).fit(self.sc(A), X[O])
        return self

    def score(self, F):
        return self.m.decision_function(self.sc(mat(F, self.cols))).reshape(F["base"].shape)


class Ann:
    def __init__(self, cols, nodes, alpha):
        self.cols, self.nodes, self.alpha = cols, nodes, alpha

    def fit(self, F, X, O, val=None):
        A, y = mat(F, self.cols, O), X[O].astype(int)
        self.sc, self.ms, self.curve = Scaler(A, self.cols), [], []
        A = self.sc(A)
        for s in range(SEEDS):
            m = MLPClassifier((self.nodes,), activation="relu", solver="adam", alpha=self.alpha, batch_size=512, learning_rate_init=0.001,
                              random_state=np.random.RandomState(s))
            for e in range(EPOCHS):                         # fixed epochs, no early stopping
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    m.partial_fit(A, y, classes=[0, 1])
                row = [s, e + 1, log_loss(y, m.predict_proba(A)[:, 1])]
                if val is not None:
                    Fv, Xv, Ov = val
                    row.append(log_loss(Xv[Ov], m.predict_proba(self.sc(mat(Fv, self.cols, Ov)))[:, 1]))
                self.curve.append(row)
            self.ms.append(m)
        return self

    def score(self, F):
        A = self.sc(mat(F, self.cols))
        return np.mean([m.predict_proba(A)[:, 1] for m in self.ms], 0).reshape(F["base"].shape)


def top10(score, O, ids):
    """Column indices of the 10 best overseas markets per title; ties by a fixed random order shared by all models."""
    out = []
    for s, o, t in zip(score, O, ids):
        tie = np.random.default_rng([2026, int(t)]).permutation(len(s))
        r = np.lexsort((tie, -np.round(s, 12)))
        out.append([c for c in r if o[c]][:10])
    return np.array(out)


def p10(score, X, O, ids):
    return np.take_along_axis(X, top10(score, O, ids), 1).mean(1)
