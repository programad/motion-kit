"""Regression checks for River Post's reusable finishes and exact sample data."""
import math
from pathlib import Path
import time
import unittest

import cairo
import numpy as np

from motionkit import camera, core as C, craftlooks as L, fx, render

FILM = Path(__file__).with_name('film.py')


class CraftTests(unittest.TestCase):
    """Exercise the actual helper paths, without GPU rendering or external media."""

    def test_pixel_palettes(self):
        """Finished pixel shots contain no undeclared colors; handheld replay is byte-identical."""
        film = render.load(str(FILM))
        for t, allowed in ((.75, film.BRANDS['pixel-art'].colors.values()), (3.05, film.LCD)):
            pal = {tuple(int(round(x*255)) for x in c[:3][::-1]) for c in allowed}
            fr = render.frame(t,.5)
            observed = {tuple(pixel[:3]) for pixel in np.unique(fr.reshape(-1,4),axis=0)}
            self.assertEqual(observed-pal,set())
            self.assertGreaterEqual(len(observed),4)
            np.testing.assert_array_equal(fr, render.frame(t,.5))

    def test_blur_inside_not_outside(self):
        """A cropped frosted panel dulls real background stripes without touching distant pixels."""
        sf=cairo.ImageSurface(cairo.FORMAT_ARGB32,273,181)
        c=cairo.Context(sf)
        for i in range(273):
            c.rectangle(i,0,1,181)
            v=float(i%2)
            C.fill(c,(v,v,v,1))
        sf.flush()
        a=np.ndarray((181,273,4),np.uint8,sf.get_data())
        before=a.copy()
        L.glass_panel(c,(41,25,190,125),19,9,(0,0,0,0))
        sf.flush()
        np.testing.assert_array_equal(a[:,:15],before[:,:15])
        self.assertLess(a[60:110,80:180,0].std(),24)
        self.assertEqual(a[65,85,3],255)

    def test_data_rejects_false_scale(self):
        """Non-finite values and missing source lines are rejected before drawing."""
        sf=cairo.ImageSurface(cairo.FORMAT_ARGB32,900,600)
        c=cairo.Context(sf)
        ink=(.1,.1,.1,1)
        for value, source in ((.5,''),(math.nan,'example'),(21,'example')):
            with self.assertRaises(ValueError):
                L.editorial_chart(c,(50,100,760,320),[('Route',[value,5])],source,1,20,ink,ink,ink)
        L.editorial_bars(c,(40,40,800,290),[('Road',19),('Ferry',11)],20,1,ink,ink,ink,'fictional ledger')

    def test_pictograms_fraction(self):
        """A 2.5-unit row draws two whole silhouettes and one visibly clipped silhouette."""
        sf=cairo.ImageSurface(cairo.FORMAT_ARGB32,900,140)
        c=cairo.Context(sf)
        def icon(ctx,x,y,s,color):
            ctx.rectangle(x,y,s,s)
            C.fill(ctx,color)
        ink=(.1,.1,.1,1)
        L.pictogram_rows(c,(20,10,850,100),[('Route',10)],4,icon,ink,ink,size=20)
        sf.flush()
        line=np.ndarray((140,900,4),np.uint8,sf.get_data())[35,:,3]>0
        padded=np.pad(line,(1,1)).astype(int)
        widths=np.flatnonzero(np.diff(padded)==-1)-np.flatnonzero(np.diff(padded)==1)
        widths=widths[widths>19]
        self.assertEqual(len(widths),3)
        self.assertEqual(widths[0],widths[1])
        self.assertAlmostEqual(widths[2]/widths[0],.5,delta=.04)

    def test_paper_holes(self):
        """The same seeded torn card re-renders identically and preserves even-odd puppet holes."""
        def draw():
            surface=cairo.ImageSurface(cairo.FORMAT_ARGB32,240,170)
            ctx=cairo.Context(surface)
            def path(c):
                c.rectangle(20,20,200,130)
                c.new_sub_path()
                c.arc(120,85,22,0,2*math.pi)
            L.paper_layer(ctx,path,(.8,.45,.37,1),gap=4,torn=True,holes=True)
            surface.flush()
            return np.ndarray((170,240,4),np.uint8,surface.get_data()).copy()
        first=draw()
        np.testing.assert_array_equal(first,draw())
        self.assertEqual(first[85,120,3],0)
        self.assertEqual(first[85,55,3],255)

    def test_camera_finish(self):
        """The hit reaches peak on time and settles without exposing any opaque frame edge."""
        cam=camera.Camera().project_on_hit(1.2,ry=.24,rx=.1,dur=1.1)
        rng=np.random.default_rng(11)
        fr=rng.integers(0,256,(540,960,4),np.uint8)
        fr[...,3]=255
        self.assertIs(cam.finish_frame(fr,.8),fr)
        self.assertIs(cam.finish_frame(fr,2.4),fr)
        peak=cam.finish_frame(fr,1.2)
        self.assertTrue((peak[...,3]==255).all())
        self.assertFalse(np.array_equal(peak,fr))
        np.testing.assert_array_equal(peak,fx.perspective_swing(fr,.1,.24))
        with self.assertRaises(ValueError):
            cam.project_on_hit(1.4)
        largest=np.repeat(np.repeat(fr,2,0),2,1)
        times=[]
        for _ in range(5):
            start=time.perf_counter()
            self.assertTrue((fx.perspective_swing(largest,.1,.24)[...,3]==255).all())
            times.append(time.perf_counter()-start)
        print(f'1080p projective swing CPU, median of five: {sorted(times)[2]:.3f} s')


if __name__=='__main__':
    unittest.main()
