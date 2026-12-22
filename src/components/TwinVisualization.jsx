import { useEffect, useRef } from 'react'
import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import './TwinVisualization.css'

function TwinVisualization({ heartRate }) {
  const stageRef = useRef(null)

  useEffect(() => {
    const stage = stageRef.current
    if (!stage) return undefined

    const scene = new THREE.Scene()
    const camera = new THREE.PerspectiveCamera(34, 1, 0.01, 100)
    const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true })
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
    renderer.outputColorSpace = THREE.SRGBColorSpace
    stage.appendChild(renderer.domElement)
    renderer.domElement.setAttribute('aria-label', 'Slowly rotating human digital twin')
    renderer.domElement.setAttribute('role', 'img')

    scene.add(new THREE.HemisphereLight(0xd9fff3, 0x17384a, 2.2))
    const keyLight = new THREE.DirectionalLight(0xffffff, 2.5)
    keyLight.position.set(3, 4, 5)
    scene.add(keyLight)

    let rotationPivot
    let modelRadius = 0
    const fitCamera = () => {
      if (!modelRadius) return
      const halfFov = Math.atan(Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * Math.min(camera.aspect, 1))
      const distance = modelRadius / Math.sin(halfFov) * 1.12
      camera.position.set(0, 0.12, distance)
      camera.lookAt(0, 0, 0)
    }
    const resize = () => {
      const { width, height } = stage.getBoundingClientRect()
      if (!width || !height) return
      renderer.setSize(width, height, false)
      camera.aspect = width / height
      camera.updateProjectionMatrix()
      fitCamera()
    }
    const resizeObserver = new ResizeObserver(resize)
    resizeObserver.observe(stage)
    resize()

    new GLTFLoader().load('/human_cartoon/scene.gltf', ({ scene: loadedModel }) => {
      const bounds = new THREE.Box3().setFromObject(loadedModel)
      const center = bounds.getCenter(new THREE.Vector3())
      const largestDimension = bounds.getSize(new THREE.Vector3()).length()
      const modelScale = 2.25 / largestDimension
      modelRadius = bounds.getBoundingSphere(new THREE.Sphere()).radius * modelScale
      loadedModel.scale.setScalar(modelScale)
      loadedModel.position.copy(center).multiplyScalar(-modelScale)
      rotationPivot = new THREE.Group()
      rotationPivot.add(loadedModel)
      scene.add(rotationPivot)
      fitCamera()
    }, undefined, (error) => {
      console.error('Unable to load the digital twin model.', error)
    })

    renderer.setAnimationLoop((time) => {
      if (rotationPivot) rotationPivot.rotation.y = time * 0.00008
      renderer.render(scene, camera)
    })

    return () => {
      renderer.setAnimationLoop(null)
      resizeObserver.disconnect()
      scene.traverse((object) => {
        if (object.geometry) object.geometry.dispose()
        if (object.material) {
          const materials = Array.isArray(object.material) ? object.material : [object.material]
          materials.forEach((material) => {
            Object.values(material).forEach((value) => {
              if (value instanceof THREE.Texture) value.dispose()
            })
            material.dispose()
          })
        }
      })
      renderer.dispose()
      stage.removeChild(renderer.domElement)
    }
  }, [])

  return <article className="twin-panel"><div className="twin-header"><div><span className="section-kicker">Biometric visualization</span><h2>Digital twin</h2></div><span className="live-label"><i /> Demo model</span></div><div className="twin-stage" ref={stageRef}><span className="callout callout-heart">estimated heart rate <b>{heartRate} bpm</b></span></div></article>
}

export default TwinVisualization
