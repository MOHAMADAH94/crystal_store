allprojects {
    repositories {
        maven { url = uri("https://maven.aliyun.com/repository/google") }
        maven { url = uri("https://maven.aliyun.com/repository/public") }
        google()
        mavenCentral()
    }
}

// Plugins declare their own buildscript repositories (google()/mavenCentral()).
// Force them onto the Aliyun mirrors and pin AGP to the locally cached 8.7.0 so
// Gradle does not try to download unavailable 8.12.1 artifacts.
subprojects {
    buildscript {
        repositories {
            maven { url = uri("https://maven.aliyun.com/repository/google") }
            maven { url = uri("https://maven.aliyun.com/repository/public") }
            maven { url = uri("https://maven.aliyun.com/repository/gradle-plugin") }
            google()
            mavenCentral()
        }
        configurations.classpath {
            resolutionStrategy.eachDependency {
                if (requested.group.startsWith("com.android.tools") && requested.version == "8.12.1") {
                    useVersion("9.1.1")
                    because("AGP 8.12.1 jars are unreachable; use the locally cached 9.1.1")
                }
            }
        }
    }
}

val newBuildDir: Directory = rootProject.layout.buildDirectory.dir("../../build").get()
rootProject.layout.buildDirectory.value(newBuildDir)

subprojects {
    val newSubprojectBuildDir: Directory = newBuildDir.dir(project.name)
    project.layout.buildDirectory.value(newSubprojectBuildDir)
}
subprojects {
    project.evaluationDependsOn(":app")
}

tasks.register<Delete>("clean") {
    delete(rootProject.layout.buildDirectory)
}
