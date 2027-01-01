"""
PIMES EEWS Model V9.5 - Release Mode Controller
Modes: MODE_0_SHADOW (Default), MODE_1_INTERNAL_REVIEW, MODE_2_CONTROLLED_PILOT, MODE_3_PUBLIC_RELEASE
"""
class ReleaseModeController:
    def __init__(self, mode="MODE_0_SHADOW"):
        self.mode = mode

    def get_mode(self):
        return self.mode
