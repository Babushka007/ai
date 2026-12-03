"""NB-SVM solis: TF-IDF pazīmes reizina ar Naive Bayes log-attiecībām."""
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin


class NBTransformer(TransformerMixin, BaseEstimator):
    """r = log(p(vārds | pozitīva) / p(vārds | negatīva)).

    Vārdiem, kas abās klasēs ir vienlīdz bieži, r ~ 0, tāpēc tie tiek apslāpēti.
    """

    def __init__(self, alpha=1.0):
        self.alpha = alpha

    def fit(self, X, y):
        y = np.asarray(y)
        pos = self.alpha + np.asarray(X[y == 1].sum(axis=0)).ravel()
        neg = self.alpha + np.asarray(X[y == 0].sum(axis=0)).ravel()
        self.r_ = np.log((pos / pos.sum()) / (neg / neg.sum()))
        return self

    def transform(self, X):
        return X.multiply(self.r_).tocsr()
